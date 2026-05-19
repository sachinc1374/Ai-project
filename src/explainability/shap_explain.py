"""
Model explainability for the fraud ensemble.

Two layers
----------
1. **Global** explanations - which features drive fraud risk overall
   (mean |SHAP| bar plot, beeswarm plot).

2. **Local** explanations - for a single transaction we return the
   top-N features that *pushed* the prediction up or down. These are
   used by the API/dashboard to populate the "Why was this flagged?"
   list. Output is human-readable English (or Hinglish-friendly
   short phrases) so non-ML reviewers can act on it.

Why we use TreeSHAP on the *base learners* (not the meta-learner):
    The meta-learner sees only 3 numbers (one per base learner). To
    explain in feature space we need to attribute back to the original
    features. We therefore compute SHAP on each base learner and
    average using the meta-learner's coefficients as weights -
    exact for a linear meta but a fair approximation for the
    isotonic-calibrated meta we ship.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


def _maybe_shap():
    try:
        import shap  # noqa
        return shap
    except Exception:  # noqa: BLE001
        return None


def _maybe_plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except Exception:  # noqa: BLE001
        return None


# --------------------------------------------------------------------------- #
# Human-readable feature -> phrase mapping
# --------------------------------------------------------------------------- #

FEATURE_PHRASES: Dict[str, str] = {
    "amount": "transaction amount",
    "tmp_log_amount": "transaction amount (log)",
    "tmp_round_amount": "round-number amount",
    "tmp_is_high_amount": "high transaction amount",
    "tmp_late_night": "late-night transaction",
    "tmp_business_hours": "business hours",
    "is_foreign": "foreign transaction",
    "is_new_device": "new/unrecognised device",
    "is_new_beneficiary": "new beneficiary",
    "card_present": "card-present transaction",
    "is_weekend": "weekend transaction",
    "thin_file": "thin credit file",
    "off_hours": "off-hours activity",
    "duplicate_claim_flag": "duplicate insurance claim",
    "low_impact_high_injury": "low-impact accident with high injury claim",
    "risk_auth_strength": "weak authentication",
    "risk_income_mismatch": "income mismatch (stated vs bureau)",
    "risk_lti": "loan-to-income ratio",
    "risk_claim_high": "claim close to sum-insured",
    "risk_premature_claim": "claim very soon after policy start",
    "risk_velocity_proxy": "velocity / behaviour anomaly",
    "credit_score": "credit score",
    "stated_income": "stated income",
    "bureau_income": "bureau-reported income",
    "wash_trade_ratio": "wash-trade ratio",
    "sum_insured": "sum insured",
    "claim_to_si_ratio": "claim to sum-insured ratio",
    "days_since_policy_start": "days since policy started",
    "provider_repeat_count": "repeat hospital provider",
    "doctor_repeat_count": "repeat doctor",
    "cust_amount_zscore": "amount unusual for this customer",
    "cust_amount_mean": "customer typical amount",
    "cust_txn_count": "customer transaction history depth",
    "te_city": "city historical fraud rate",
    "te_home_city": "home-city historical fraud rate",
    "te_geo_mismatch": "geo mismatch (txn city vs home)",
    "dev_is_known": "device known to customer",
    "dev_is_unknown": "device not seen before for customer",
    "hour": "time of day",
    "age": "customer age",
    "income_inr": "customer income",
    "tenure_months": "customer tenure",
}


def _humanise(name: str) -> str:
    if name in FEATURE_PHRASES:
        return FEATURE_PHRASES[name]
    if name.startswith("velo_count_"):
        return f"recent transaction count ({name.split('_')[-1]} window)"
    if name.startswith("velo_amount_"):
        return f"recent transaction amount ({name.split('_')[-1]} window)"
    if "_" in name:
        # one-hot encoded: domain_BANKING, txn_type_UPI, ...
        prefix, _, value = name.partition("_")
        return f"{prefix.replace('_', ' ')} = {value}"
    return name.replace("_", " ")


# --------------------------------------------------------------------------- #
# Explainer
# --------------------------------------------------------------------------- #

@dataclass
class FraudExplainer:
    """Explain predictions of a FraudEnsemble.

    Notes
    -----
    The first call to `explain_one` is slightly slower because TreeSHAP
    explainers are built lazily and cached.
    """

    model: Any                                  # FraudEnsemble
    background_size: int = 200
    _shap_explainers: Dict[str, Any] = None     # type: ignore
    _background: Optional[pd.DataFrame] = None
    _meta_weights: Optional[Dict[str, float]] = None

    def __post_init__(self) -> None:
        self._shap_explainers = {}

    # ------------------------------------------------------------------ #
    # Setup
    # ------------------------------------------------------------------ #

    def fit(self, X_background: pd.DataFrame) -> "FraudExplainer":
        """Cache a background sample for SHAP and derive meta-weights."""
        if len(X_background) > self.background_size:
            X_background = X_background.sample(
                n=self.background_size, random_state=0)
        self._background = X_background.reset_index(drop=True)

        # equal weights are a safe fallback; with linear meta we could
        # extract actual coefficients, but isotonic calibration wraps
        # them, so we average instead.
        n = len(self.model.base_models_)
        self._meta_weights = {name: 1.0 / n
                              for name in self.model.base_models_}
        return self

    # ------------------------------------------------------------------ #
    # Core
    # ------------------------------------------------------------------ #

    def _get_explainer(self, name: str, model: Any) -> Any:
        shap = _maybe_shap()
        if shap is None:
            return None
        if name in self._shap_explainers:
            return self._shap_explainers[name]

        # TreeExplainer for tree models, fallback to KernelExplainer otherwise
        try:
            expl = shap.TreeExplainer(model)
        except Exception:  # noqa: BLE001
            expl = shap.Explainer(model.predict_proba, self._background)
        self._shap_explainers[name] = expl
        return expl

    def _shap_values_for_row(self, X_row: pd.DataFrame) -> np.ndarray:
        """Return weighted average SHAP values across base learners."""
        shap = _maybe_shap()
        if shap is None or self._meta_weights is None:
            return np.zeros(X_row.shape[1])

        agg = np.zeros(X_row.shape[1], dtype=float)
        total_w = 0.0
        for name, model in self.model.base_models_.items():
            expl = self._get_explainer(name, model)
            if expl is None:
                continue
            try:
                vals = expl.shap_values(X_row.values)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(vals, list):                 # binary-class returns [neg, pos]
                vals = vals[1] if len(vals) > 1 else vals[0]
            vals = np.asarray(vals).reshape(-1)
            if vals.shape[0] != X_row.shape[1]:
                # some explainers return (n_samples, n_features)
                vals = np.asarray(vals).reshape(-1, X_row.shape[1])[0]
            w = self._meta_weights.get(name, 0.0)
            agg += w * vals
            total_w += w
        return agg / max(total_w, 1e-9)

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def explain_one(
        self,
        X_row: pd.DataFrame,
        top_k: int = 6,
    ) -> Dict[str, Any]:
        """Return a JSON-serialisable explanation for a single row."""
        if X_row.shape[0] != 1:
            raise ValueError("explain_one expects exactly one row.")

        # align columns with training
        X_row = X_row.reindex(columns=self.model.feature_names_, fill_value=0.0)

        proba = float(self.model.predict_proba(X_row)[0, 1])
        decision = "BLOCK" if proba >= self.model.threshold_ else "ALLOW"

        contribs = self._shap_values_for_row(X_row)
        feature_names = list(X_row.columns)
        # rank by magnitude
        order = np.argsort(-np.abs(contribs))
        top_features: List[Dict[str, Any]] = []
        seen_phrases: set = set()
        for idx in order:
            phrase = _humanise(feature_names[idx])
            if phrase in seen_phrases:
                continue                                # de-duplicate one-hot variants
            seen_phrases.add(phrase)
            top_features.append({
                "feature": feature_names[idx],
                "human": phrase,
                "value": _to_native(X_row.iloc[0, idx]),
                "shap_contribution": float(contribs[idx]),
                "direction": "increases_risk" if contribs[idx] > 0 else "decreases_risk",
            })
            if len(top_features) >= top_k:
                break

        # narrative reasons (top 3 risk-increasers)
        reasons = [
            f"{f['human']} (value: {f['value']})"
            for f in top_features
            if f["direction"] == "increases_risk"
        ][:3]

        return {
            "fraud_probability": proba,
            "threshold": float(self.model.threshold_),
            "decision": decision,
            "top_features": top_features,
            "reasons": reasons,
        }

    # ------------------------------------------------------------------ #
    # Global explainability
    # ------------------------------------------------------------------ #

    def global_importance(
        self,
        X_sample: pd.DataFrame,
        plot_path: Optional[Path] = None,
        top_k: int = 25,
    ) -> pd.DataFrame:
        """Mean |SHAP| importance across `X_sample`. Saves a bar plot if path given."""
        shap = _maybe_shap()
        plt = _maybe_plt()
        if shap is None:
            print("[explainer] SHAP not installed - falling back to model "
                  "feature_importances_ where available.")
            return self._fallback_importance(top_k)

        X_sample = X_sample.reindex(
            columns=self.model.feature_names_, fill_value=0.0).head(500)

        agg = np.zeros(X_sample.shape[1])
        total_w = 0.0
        for name, model in self.model.base_models_.items():
            expl = self._get_explainer(name, model)
            if expl is None:
                continue
            try:
                vals = expl.shap_values(X_sample.values)
            except Exception:  # noqa: BLE001
                continue
            if isinstance(vals, list):
                vals = vals[1] if len(vals) > 1 else vals[0]
            vals = np.asarray(vals)
            if vals.ndim == 1:
                vals = vals.reshape(1, -1)
            w = self._meta_weights.get(name, 0.0)
            agg += w * np.abs(vals).mean(axis=0)
            total_w += w
        agg /= max(total_w, 1e-9)

        df = pd.DataFrame({
            "feature": self.model.feature_names_,
            "human": [_humanise(f) for f in self.model.feature_names_],
            "mean_abs_shap": agg,
        }).sort_values("mean_abs_shap", ascending=False).head(top_k)

        if plot_path is not None and plt is not None:
            plot_path = Path(plot_path)
            plot_path.parent.mkdir(parents=True, exist_ok=True)
            plt.figure(figsize=(8, max(4, 0.3 * len(df))))
            plt.barh(df["human"][::-1], df["mean_abs_shap"][::-1],
                      color="#6366f1")
            plt.xlabel("mean |SHAP value| (impact on fraud probability)")
            plt.title(f"Top-{top_k} Global Feature Importance")
            plt.tight_layout()
            plt.savefig(plot_path, dpi=120)
            plt.close()
        return df

    # ------------------------------------------------------------------ #
    # Fallback when SHAP is unavailable
    # ------------------------------------------------------------------ #

    def _fallback_importance(self, top_k: int) -> pd.DataFrame:
        feats = self.model.feature_names_
        agg = np.zeros(len(feats))
        weighted = 0.0
        for name, model in self.model.base_models_.items():
            if not hasattr(model, "feature_importances_"):
                continue
            imp = np.asarray(model.feature_importances_)
            if imp.shape[0] == len(feats):
                w = self._meta_weights.get(name, 0.0) if self._meta_weights else 1.0
                agg += w * imp
                weighted += w
        if weighted > 0:
            agg /= weighted
        return pd.DataFrame({
            "feature": feats,
            "human": [_humanise(f) for f in feats],
            "mean_abs_shap": agg,
        }).sort_values("mean_abs_shap", ascending=False).head(top_k)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _to_native(v: Any) -> Any:
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v
