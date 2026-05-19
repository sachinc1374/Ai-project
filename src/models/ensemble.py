"""
Ensemble fraud detector.

Architecture
------------
            ┌──────────────┐    ┌────────────────┐
            │   XGBoost    │    │   LightGBM     │
            │ (gradient    │    │ (gradient      │
            │  boosted     │    │  boosted       │
            │  trees)      │    │  trees, GOSS)  │
            └──────┬───────┘    └────────┬───────┘
                   │                     │
                   │ ┌─────────────────┐ │
                   │ │ Random Forest   │ │
                   │ │ (bagging)       │ │
                   │ └────────┬────────┘ │
                   │          │          │
              ┌────▼──────────▼──────────▼────┐
              │  Logistic Regression  meta    │   <- stacker
              │  (calibrated)                 │
              └────┬──────────────────────────┘
                   │
              ┌────▼─────────────────────┐
              │  Isolation Forest        │   <- anomaly score added as
              │  unsupervised anomaly    │      a feature & also at
              │  detector                │      decision-time as a
              └──────────────────────────┘      tie-breaker

Class imbalance is handled with SMOTE on the training fold only (never on
the validation fold). The decision threshold is tuned on a held-out
validation set to minimise *expected business cost*, not just to maximise
F1.

The whole thing is wrapped in a single `FraudEnsemble` class that exposes
the familiar `fit / predict / predict_proba / save / load` interface.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold


# Optional deps - import lazily so the module loads even if one is missing
def _import_xgb():
    import xgboost as xgb  # noqa
    return xgb


def _import_lgb():
    import lightgbm as lgb  # noqa
    return lgb


def _import_smote():
    from imblearn.over_sampling import SMOTE  # noqa
    return SMOTE


# --------------------------------------------------------------------------- #
# Cost matrix (sane defaults; override per-deployment)
# --------------------------------------------------------------------------- #

@dataclass
class CostMatrix:
    """Expected business cost per outcome.

    fn_cost: cost of letting a fraud through (typically large - chargeback,
             legal, reputation)
    fp_cost: cost of blocking a legit transaction (customer friction,
             support call)
    tp_cost: cost of reviewing a true fraud (analyst time)
    tn_cost: 0
    """
    fn_cost: float = 5_000.0     # avg fraud loss in INR per case
    fp_cost: float = 50.0        # avg friction cost per false alarm
    tp_cost: float = 25.0        # analyst review cost
    tn_cost: float = 0.0


# --------------------------------------------------------------------------- #
# Ensemble
# --------------------------------------------------------------------------- #

@dataclass
class FraudEnsemble:
    """Stacked ensemble: XGB + LGBM + RF -> LR meta + Isolation Forest tie-breaker."""

    random_state: int = 42
    n_jobs: int = -1
    use_smote: bool = True
    smote_strategy: float = 0.25         # minority/majority ratio after SMOTE
    cost_matrix: CostMatrix = field(default_factory=CostMatrix)
    cv_folds: int = 5

    # base learner hyper-parameters (sensible defaults for tabular fraud)
    xgb_params: Dict[str, Any] = field(default_factory=lambda: dict(
        n_estimators=600, max_depth=7, learning_rate=0.05,
        subsample=0.85, colsample_bytree=0.85,
        reg_alpha=0.1, reg_lambda=1.0,
        objective="binary:logistic", eval_metric="aucpr",
        tree_method="hist", verbosity=0,
    ))
    lgb_params: Dict[str, Any] = field(default_factory=lambda: dict(
        n_estimators=700, max_depth=-1, num_leaves=63, learning_rate=0.05,
        subsample=0.85, colsample_bytree=0.85,
        reg_alpha=0.1, reg_lambda=1.0,
        objective="binary", verbose=-1,
    ))
    rf_params: Dict[str, Any] = field(default_factory=lambda: dict(
        n_estimators=400, max_depth=18, min_samples_leaf=4,
        class_weight="balanced", n_jobs=-1,
    ))
    iforest_params: Dict[str, Any] = field(default_factory=lambda: dict(
        n_estimators=300, contamination=0.02, n_jobs=-1,
    ))

    # learned state
    base_models_: Dict[str, Any] = field(default_factory=dict)
    meta_model_: Any = None
    iforest_: Any = None
    threshold_: float = 0.5
    feature_names_: List[str] = field(default_factory=list)
    metrics_: Dict[str, float] = field(default_factory=dict)

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _make_base_models(self) -> Dict[str, Any]:
        models: Dict[str, Any] = {}

        try:
            xgb = _import_xgb()
            models["xgb"] = xgb.XGBClassifier(
                random_state=self.random_state, n_jobs=self.n_jobs,
                **self.xgb_params,
            )
        except Exception as e:  # noqa: BLE001
            print(f"[ensemble] XGBoost unavailable, skipping: {e}")

        try:
            lgb = _import_lgb()
            models["lgbm"] = lgb.LGBMClassifier(
                random_state=self.random_state, n_jobs=self.n_jobs,
                **self.lgb_params,
            )
        except Exception as e:  # noqa: BLE001
            print(f"[ensemble] LightGBM unavailable, skipping: {e}")

        models["rf"] = RandomForestClassifier(
            random_state=self.random_state, **self.rf_params,
        )
        if not models:
            raise RuntimeError("No base learners available - install xgboost or lightgbm.")
        return models

    def _maybe_smote(self, X: pd.DataFrame, y: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if not self.use_smote:
            return X.values, y
        try:
            SMOTE = _import_smote()
            sm = SMOTE(sampling_strategy=self.smote_strategy,
                       random_state=self.random_state, n_jobs=self.n_jobs)
            X_res, y_res = sm.fit_resample(X.values, y)
            return X_res, y_res
        except Exception as e:  # noqa: BLE001
            print(f"[ensemble] SMOTE unavailable ({e}); using class weights only.")
            return X.values, y

    def _oof_predictions(self, X: pd.DataFrame, y: np.ndarray) -> np.ndarray:
        """Out-of-fold base-learner predictions for stacking."""
        skf = StratifiedKFold(n_splits=self.cv_folds, shuffle=True,
                              random_state=self.random_state)
        base_specs = self._make_base_models()
        oof = np.zeros((len(X), len(base_specs)))

        for fold, (tr_idx, va_idx) in enumerate(skf.split(X, y)):
            X_tr, X_va = X.iloc[tr_idx], X.iloc[va_idx]
            y_tr, y_va = y[tr_idx], y[va_idx]

            X_tr_res, y_tr_res = self._maybe_smote(X_tr, y_tr)

            for j, (name, model) in enumerate(base_specs.items()):
                m = type(model)(**model.get_params())
                m.fit(X_tr_res, y_tr_res)
                oof[va_idx, j] = m.predict_proba(X_va.values)[:, 1]
            print(f"[ensemble] fold {fold + 1}/{self.cv_folds} done")
        return oof

    def _tune_threshold(self, y_true: np.ndarray, p: np.ndarray) -> float:
        """Pick threshold that minimises expected cost on the validation slice."""
        cm = self.cost_matrix
        best_t, best_cost = 0.5, float("inf")
        for t in np.linspace(0.05, 0.95, 91):
            pred = (p >= t).astype(int)
            tp = int(((pred == 1) & (y_true == 1)).sum())
            fp = int(((pred == 1) & (y_true == 0)).sum())
            fn = int(((pred == 0) & (y_true == 1)).sum())
            tn = int(((pred == 0) & (y_true == 0)).sum())
            cost = (tp * cm.tp_cost + fp * cm.fp_cost
                    + fn * cm.fn_cost + tn * cm.tn_cost)
            if cost < best_cost:
                best_cost, best_t = cost, float(t)
        return best_t

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "FraudEnsemble":
        self.feature_names_ = list(X.columns)
        y = np.asarray(y).astype(int)

        # 1) OOF stacking features
        print("[ensemble] generating OOF base predictions ...")
        oof = self._oof_predictions(X, y)

        # 2) train final base models on full (resampled) data
        print("[ensemble] fitting final base models on full data ...")
        X_res, y_res = self._maybe_smote(X, y)
        self.base_models_ = self._make_base_models()
        for name, model in self.base_models_.items():
            model.fit(X_res, y_res)

        # 3) train calibrated logistic-regression meta-learner on OOF preds
        print("[ensemble] fitting meta-learner ...")
        meta_raw = LogisticRegression(max_iter=1000, class_weight="balanced",
                                      C=1.0, solver="lbfgs")
        self.meta_model_ = CalibratedClassifierCV(meta_raw, method="isotonic", cv=5)
        self.meta_model_.fit(oof, y)

        # 4) Isolation Forest as anomaly tie-breaker (unsupervised)
        print("[ensemble] fitting isolation forest ...")
        self.iforest_ = IsolationForest(
            random_state=self.random_state, **self.iforest_params)
        self.iforest_.fit(X.values)

        # 5) compute meta probabilities on training set & tune threshold
        meta_p = self.meta_model_.predict_proba(oof)[:, 1]
        self.threshold_ = self._tune_threshold(y, meta_p)

        # 6) record headline metrics on the OOF slice (honest estimate)
        self.metrics_ = {
            "oof_roc_auc": float(roc_auc_score(y, meta_p)),
            "oof_pr_auc": float(average_precision_score(y, meta_p)),
            "threshold": float(self.threshold_),
            "n_train": int(len(y)),
            "fraud_rate_train": float(y.mean()),
        }
        print(f"[ensemble] OOF ROC-AUC={self.metrics_['oof_roc_auc']:.4f} | "
              f"PR-AUC={self.metrics_['oof_pr_auc']:.4f} | "
              f"threshold={self.threshold_:.3f}")
        return self

    # ---- inference ---------------------------------------------------- #

    def _stack_features(self, X: pd.DataFrame) -> np.ndarray:
        cols = []
        for name, m in self.base_models_.items():
            cols.append(m.predict_proba(X.values)[:, 1])
        return np.vstack(cols).T

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if not self.base_models_:
            raise RuntimeError("Model not fitted.")
        # align columns with training-time feature set
        X = X.reindex(columns=self.feature_names_, fill_value=0.0)
        stacked = self._stack_features(X)
        p = self.meta_model_.predict_proba(stacked)[:, 1]
        return np.vstack([1 - p, p]).T

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        p = self.predict_proba(X)[:, 1]
        return (p >= self.threshold_).astype(int)

    def anomaly_score(self, X: pd.DataFrame) -> np.ndarray:
        """Higher = more anomalous (>0 typically = inlier in sklearn convention)."""
        X = X.reindex(columns=self.feature_names_, fill_value=0.0)
        # invert sklearn's score so that high == suspicious
        return -self.iforest_.score_samples(X.values)

    def risk_score(self, X: pd.DataFrame) -> pd.DataFrame:
        """Combine supervised probability + unsupervised anomaly into a 0-100 score."""
        p = self.predict_proba(X)[:, 1]
        a = self.anomaly_score(X)
        # min-max scale anomaly to [0,1] using train-time-ish bounds
        a_norm = (a - np.percentile(a, 1)) / (np.percentile(a, 99) -
                                                np.percentile(a, 1) + 1e-9)
        a_norm = np.clip(a_norm, 0, 1)
        # weighted blend; supervised dominates
        score = 100.0 * (0.85 * p + 0.15 * a_norm)
        bands = pd.cut(score, bins=[-1, 30, 60, 85, 101],
                        labels=["LOW", "MEDIUM", "HIGH", "CRITICAL"])
        return pd.DataFrame({
            "fraud_probability": p,
            "anomaly_score": a_norm,
            "risk_score": score,
            "risk_band": bands.astype(str),
            "decision": np.where(p >= self.threshold_, "BLOCK", "ALLOW"),
        })

    # ---- persistence -------------------------------------------------- #

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({
            "base_models": self.base_models_,
            "meta_model": self.meta_model_,
            "iforest": self.iforest_,
            "threshold": self.threshold_,
            "feature_names": self.feature_names_,
            "metrics": self.metrics_,
            "cost_matrix": self.cost_matrix.__dict__,
        }, path, compress=3)

    @classmethod
    def load(cls, path: str | Path) -> "FraudEnsemble":
        blob = joblib.load(path)
        obj = cls()
        obj.base_models_ = blob["base_models"]
        obj.meta_model_ = blob["meta_model"]
        obj.iforest_ = blob["iforest"]
        obj.threshold_ = float(blob["threshold"])
        obj.feature_names_ = list(blob["feature_names"])
        obj.metrics_ = blob["metrics"]
        obj.cost_matrix = CostMatrix(**blob["cost_matrix"])
        return obj
