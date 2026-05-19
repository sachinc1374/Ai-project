"""
FastAPI real-time fraud-scoring service.

Endpoints
---------
GET  /healthz                -> liveness + model version + headline metrics
POST /score                  -> score a single transaction
POST /score/batch            -> score a list of transactions (up to 1000)
POST /explain                -> full SHAP explanation for one transaction
GET  /global-importance      -> top global features (cached)
GET  /docs                   -> Swagger UI (auto)

Run locally:
    uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 2

Hot reload:
    uvicorn api.main:app --reload

The service expects two artifacts on disk:
    - artifacts/models/feature_engineer.pkl
    - artifacts/models/fraud_ensemble.pkl
Both are produced by `scripts/train.py`.
"""

from __future__ import annotations

import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from src.explainability import FraudExplainer
from src.features import FraudFeatureEngineer
from src.models import FraudEnsemble

from api.schemas import (
    BatchScoreRequest,
    BatchScoreResponse,
    HealthResponse,
    ScoreResponse,
    TopFeature,
    TransactionRequest,
)


# --------------------------------------------------------------------------- #
# Globals (populated at startup)
# --------------------------------------------------------------------------- #

logger = logging.getLogger("fraud-api")
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

ARTIFACT_DIR = Path(os.getenv("FRAUD_ARTIFACT_DIR", "artifacts/models"))
MODEL_VERSION = os.getenv("FRAUD_MODEL_VERSION", "1.0.0")

state: Dict[str, Any] = {
    "model": None,
    "engineer": None,
    "explainer": None,
    "background": None,
    "global_importance": None,
}


# --------------------------------------------------------------------------- #
# Lifespan: load artifacts once
# --------------------------------------------------------------------------- #

@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.info("Loading model artifacts from %s ...", ARTIFACT_DIR)
    eng_path = ARTIFACT_DIR / "feature_engineer.pkl"
    model_path = ARTIFACT_DIR / "fraud_ensemble.pkl"
    bg_path = ARTIFACT_DIR / "explainer_background.parquet"

    if not eng_path.exists() or not model_path.exists():
        logger.warning("Artifacts missing - run `python -m scripts.train` first.")
    else:
        state["engineer"] = joblib.load(eng_path)
        state["model"] = FraudEnsemble.load(model_path)

        explainer = FraudExplainer(model=state["model"])
        if bg_path.exists():
            bg = pd.read_parquet(bg_path)
            state["background"] = bg
            explainer.fit(bg)
        state["explainer"] = explainer

        # pre-compute global importance (cheap fallback if SHAP missing)
        if state["background"] is not None:
            try:
                state["global_importance"] = explainer.global_importance(
                    state["background"], top_k=25,
                ).to_dict(orient="records")
            except Exception as e:                     # noqa: BLE001
                logger.warning("Global importance failed: %s", e)
                state["global_importance"] = []

        logger.info("Model loaded. threshold=%.3f, features=%d",
                    state["model"].threshold_, len(state["model"].feature_names_))
    yield
    logger.info("Shutting down fraud-api.")


# --------------------------------------------------------------------------- #
# App
# --------------------------------------------------------------------------- #

app = FastAPI(
    title="God-Level Fraud Detection API",
    description=(
        "Production-grade fraud-detection service for Banking, Finance and "
        "Insurance. Returns a calibrated fraud probability, a 0-100 risk "
        "score, a BLOCK/REVIEW/ALLOW decision, and SHAP-based reasons for "
        "every prediction."
    ),
    version=MODEL_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _ensure_loaded() -> None:
    if state["model"] is None or state["engineer"] is None:
        raise HTTPException(
            status_code=503,
            detail="Model not loaded. Train the model first: "
                   "`python -m scripts.train`",
        )


def _payload_to_frame(payload: TransactionRequest) -> pd.DataFrame:
    d = payload.model_dump()
    # ensure timestamp is pandas-friendly
    d["timestamp"] = pd.to_datetime(d["timestamp"])
    return pd.DataFrame([d])


def _score_one(row_df: pd.DataFrame, txn_id: str,
               include_explanation: bool = True) -> ScoreResponse:
    t0 = time.perf_counter()
    engineer: FraudFeatureEngineer = state["engineer"]
    model: FraudEnsemble = state["model"]
    explainer: FraudExplainer = state["explainer"]

    X = engineer.transform(row_df)
    risk = model.risk_score(X).iloc[0]
    proba = float(risk["fraud_probability"])
    rscore = float(risk["risk_score"])
    band = str(risk["risk_band"])
    decision = "BLOCK" if proba >= model.threshold_ else (
        "REVIEW" if band in {"HIGH", "CRITICAL"} else "ALLOW"
    )

    reasons: List[str] = []
    top_features: List[TopFeature] = []
    if include_explanation and explainer is not None:
        try:
            explanation = explainer.explain_one(X, top_k=6)
            reasons = explanation["reasons"]
            top_features = [TopFeature(**f) for f in explanation["top_features"]]
        except Exception as e:                          # noqa: BLE001
            logger.warning("Explanation failed for %s: %s", txn_id, e)

    return ScoreResponse(
        txn_id=txn_id,
        fraud_probability=proba,
        risk_score=rscore,
        risk_band=band,                                  # type: ignore[arg-type]
        decision=decision,                               # type: ignore[arg-type]
        threshold=float(model.threshold_),
        anomaly_score=float(risk["anomaly_score"]),
        reasons=reasons,
        top_features=top_features,
        model_version=MODEL_VERSION,
        latency_ms=(time.perf_counter() - t0) * 1000.0,
    )


# --------------------------------------------------------------------------- #
# Routes
# --------------------------------------------------------------------------- #

@app.get("/healthz", response_model=HealthResponse, tags=["meta"])
def healthz() -> HealthResponse:
    if state["model"] is None:
        return HealthResponse(
            status="loading",
            model_version=MODEL_VERSION,
            metrics={},
            feature_count=0,
        )
    return HealthResponse(
        status="ok",
        model_version=MODEL_VERSION,
        metrics=state["model"].metrics_,
        feature_count=len(state["model"].feature_names_),
    )


@app.post("/score", response_model=ScoreResponse, tags=["scoring"])
def score(req: TransactionRequest) -> ScoreResponse:
    _ensure_loaded()
    return _score_one(_payload_to_frame(req), req.txn_id,
                      include_explanation=True)


@app.post("/score/batch", response_model=BatchScoreResponse, tags=["scoring"])
def score_batch(req: BatchScoreRequest) -> BatchScoreResponse:
    _ensure_loaded()
    if len(req.transactions) == 0:
        raise HTTPException(status_code=400, detail="No transactions submitted.")
    if len(req.transactions) > 1000:
        raise HTTPException(status_code=413,
                             detail="Batch size limited to 1000 transactions.")

    rows = [t.model_dump() for t in req.transactions]
    for r in rows:
        r["timestamp"] = pd.to_datetime(r["timestamp"])
    df = pd.DataFrame(rows)
    X = state["engineer"].transform(df)
    risk = state["model"].risk_score(X).reset_index(drop=True)

    results: List[ScoreResponse] = []
    decisions: Dict[str, int] = {"BLOCK": 0, "REVIEW": 0, "ALLOW": 0}
    bands: Dict[str, int] = {"LOW": 0, "MEDIUM": 0, "HIGH": 0, "CRITICAL": 0}

    for i, t in enumerate(req.transactions):
        proba = float(risk.loc[i, "fraud_probability"])
        rscore = float(risk.loc[i, "risk_score"])
        band = str(risk.loc[i, "risk_band"])
        thr = float(state["model"].threshold_)
        decision = "BLOCK" if proba >= thr else (
            "REVIEW" if band in {"HIGH", "CRITICAL"} else "ALLOW"
        )
        decisions[decision] += 1
        bands[band] += 1
        results.append(ScoreResponse(
            txn_id=t.txn_id,
            fraud_probability=proba,
            risk_score=rscore,
            risk_band=band,                              # type: ignore[arg-type]
            decision=decision,                           # type: ignore[arg-type]
            threshold=thr,
            anomaly_score=float(risk.loc[i, "anomaly_score"]),
            reasons=[],                                  # batch skips heavy SHAP
            top_features=[],
            model_version=MODEL_VERSION,
            latency_ms=0.0,
        ))

    return BatchScoreResponse(
        results=results,
        summary={
            "n": len(results),
            "decisions": decisions,
            "risk_bands": bands,
            "fraud_rate_estimate": sum(r.fraud_probability for r in results) / len(results),
        },
    )


@app.post("/explain", tags=["explainability"])
def explain(req: TransactionRequest) -> Dict[str, Any]:
    _ensure_loaded()
    if state["explainer"] is None:
        raise HTTPException(status_code=503, detail="Explainer not initialised.")
    df = _payload_to_frame(req)
    X = state["engineer"].transform(df)
    return state["explainer"].explain_one(X, top_k=10)


@app.get("/global-importance", tags=["explainability"])
def global_importance() -> Dict[str, Any]:
    _ensure_loaded()
    return {
        "model_version": MODEL_VERSION,
        "top_features": state.get("global_importance") or [],
    }


@app.get("/", tags=["meta"])
def root() -> Dict[str, str]:
    return {
        "service": "God-Level Fraud Detection API",
        "version": MODEL_VERSION,
        "docs": "/docs",
        "health": "/healthz",
    }
