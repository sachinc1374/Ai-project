"""
Streamlit dashboard for the God-Level Fraud Detection system.

Run:
    streamlit run dashboard/app.py

Pages
-----
1. Overview              -> headline metrics, model card, decision split.
2. Live Scoring          -> form to score a single transaction with SHAP
                            "why was this flagged?" reasoning.
3. Batch Analysis        -> upload a CSV / pick a saved sample and inspect
                            risk band distribution + lift charts.
4. Model Explainability  -> global feature importance, calibration,
                            per-domain & per-typology performance.
5. Monitoring            -> recent decisions log + drift hint (PSI on
                            score distribution).

The dashboard is decoupled from the API: it loads the artifacts directly
from disk so you can demo it without a running uvicorn.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
import pandas as pd
import streamlit as st

# allow `streamlit run dashboard/app.py` from repo root or dashboard dir
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.explainability import FraudExplainer        # noqa: E402
from src.features import FraudFeatureEngineer        # noqa: E402
from src.models import FraudEnsemble                  # noqa: E402


# --------------------------------------------------------------------------- #
# Page setup
# --------------------------------------------------------------------------- #

st.set_page_config(
    page_title="God-Level Fraud Detection",
    page_icon="🛡️",
    layout="wide",
)

ARTIFACT_DIR = Path(os.getenv("FRAUD_ARTIFACT_DIR", "artifacts/models"))
REPORT_PATH = Path("artifacts/reports/evaluation_report.json")
PLOT_DIR = Path("artifacts/plots")


# --------------------------------------------------------------------------- #
# Cached loaders
# --------------------------------------------------------------------------- #

@st.cache_resource(show_spinner="Loading fraud model ...")
def load_artifacts() -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "model": None, "engineer": None, "explainer": None,
        "background": None, "report": None,
    }
    eng = ARTIFACT_DIR / "feature_engineer.pkl"
    mdl = ARTIFACT_DIR / "fraud_ensemble.pkl"
    bg = ARTIFACT_DIR / "explainer_background.parquet"
    if not (eng.exists() and mdl.exists()):
        return out
    out["engineer"] = joblib.load(eng)
    out["model"] = FraudEnsemble.load(mdl)
    if bg.exists():
        bg_df = pd.read_parquet(bg)
        out["background"] = bg_df
        explainer = FraudExplainer(model=out["model"]).fit(bg_df)
        out["explainer"] = explainer
    if REPORT_PATH.exists():
        out["report"] = json.loads(REPORT_PATH.read_text())
    return out


def fmt_pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def fmt_inr(x: float) -> str:
    return f"₹{x:,.0f}"


# --------------------------------------------------------------------------- #
# Sidebar - global state
# --------------------------------------------------------------------------- #

ctx = load_artifacts()
model = ctx["model"]
engineer = ctx["engineer"]
explainer = ctx["explainer"]
background = ctx["background"]
report = ctx["report"]

st.sidebar.title("🛡️  Fraud Detection")
st.sidebar.caption("Banking · Finance · Insurance")

if model is None:
    st.sidebar.error("Model artifacts not found.\n\n"
                     "Run `python -m scripts.train` first.")
else:
    st.sidebar.success(f"Model loaded · v{model.metrics_.get('threshold', 0.5):.3f}")
    st.sidebar.metric("OOF ROC-AUC", f"{model.metrics_.get('oof_roc_auc', 0):.4f}")
    st.sidebar.metric("OOF PR-AUC", f"{model.metrics_.get('oof_pr_auc', 0):.4f}")
    st.sidebar.metric("Threshold", f"{model.threshold_:.3f}")

PAGE = st.sidebar.radio(
    "Navigate",
    ["Overview", "Live Scoring", "Batch Analysis",
     "Model Explainability", "Monitoring"],
)


# --------------------------------------------------------------------------- #
# Page 1 - Overview
# --------------------------------------------------------------------------- #

def page_overview() -> None:
    st.title("🛡️  God-Level Fraud Detection")
    st.caption("Production-grade ensemble for Banking, Finance and Insurance fraud.")

    if model is None or report is None:
        st.warning("Train the model to see metrics. "
                   "Run `python -m scripts.train`.")
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ROC-AUC", f"{report['roc_auc']:.4f}")
    c2.metric("PR-AUC", f"{report['pr_auc']:.4f}")
    c3.metric("KS", f"{report['ks_statistic']:.4f}")
    c4.metric("Threshold", f"{report['threshold']:.3f}")

    c1, c2, c3, c4 = st.columns(4)
    cm = report["confusion_matrix"]
    c1.metric("True Positives", cm["tp"])
    c2.metric("False Positives", cm["fp"])
    c3.metric("False Negatives", cm["fn"])
    c4.metric("True Negatives", cm["tn"])

    st.subheader("Business Impact")
    bc = report["business_cost"]
    c1, c2, c3 = st.columns(3)
    c1.metric("Loss without model", fmt_inr(bc["baseline_block_nothing"]))
    c2.metric("Loss with model", fmt_inr(bc["total_inr"]))
    c3.metric("Savings", fmt_inr(bc["savings_inr"]),
              delta=f"{bc['savings_pct']:.1f}%")

    st.subheader("Performance plots")
    pc1, pc2 = st.columns(2)
    for col, name in zip([pc1, pc2, pc1, pc2, pc1, pc2, pc1],
                         ["roc_curve.png", "pr_curve.png",
                          "confusion_matrix.png", "calibration_curve.png",
                          "score_distribution.png", "per_typology_recall.png",
                          "cost_vs_threshold.png"]):
        path = PLOT_DIR / name
        if path.exists():
            col.image(str(path), caption=name.replace("_", " ").replace(".png", ""))


# --------------------------------------------------------------------------- #
# Page 2 - Live scoring
# --------------------------------------------------------------------------- #

def page_live_scoring() -> None:
    st.title("⚡ Live Transaction Scoring")
    st.caption("Score a single transaction in real time and see *why* it was flagged.")

    if model is None or engineer is None:
        st.warning("Model not loaded.")
        return

    with st.form("score_form", clear_on_submit=False):
        c1, c2, c3 = st.columns(3)
        domain = c1.selectbox("Domain", ["BANKING", "FINANCE", "INSURANCE"])
        txn_type_options = {
            "BANKING": ["CARD_POS", "CARD_CNP", "UPI", "NEFT", "ATM"],
            "FINANCE": ["LOAN", "TRADE"],
            "INSURANCE": ["CLAIM"],
        }[domain]
        txn_type = c2.selectbox("Transaction type", txn_type_options)
        amount = c3.number_input("Amount (INR)", min_value=0.0, value=25_000.0,
                                  step=1000.0)

        c1, c2, c3 = st.columns(3)
        merchant_category = c1.text_input("Merchant / category", "ECOMMERCE")
        city = c2.selectbox("Transaction city", [
            "Mumbai", "Delhi", "Bengaluru", "Chennai", "Hyderabad",
            "Kolkata", "Pune", "Dubai", "Singapore", "Lagos"])
        home_city = c3.selectbox("Home city", [
            "Mumbai", "Delhi", "Bengaluru", "Chennai", "Hyderabad",
            "Kolkata", "Pune"])

        c1, c2, c3, c4 = st.columns(4)
        hour = c1.slider("Hour of day", 0, 23, 14)
        is_foreign = c2.checkbox("Foreign", value=(city in {"Dubai", "Singapore", "Lagos"}))
        is_new_device = c3.checkbox("New device")
        is_new_beneficiary = c4.checkbox("New beneficiary")

        c1, c2, c3, c4 = st.columns(4)
        device_type = c1.selectbox("Device", ["Android", "iOS", "Web-Chrome",
                                                 "Web-Safari", "POS"])
        auth_method = c2.selectbox("Auth", ["BIOMETRIC", "3DS", "PIN", "OTP", "NONE"])
        card_present = c3.checkbox("Card present")
        kyc_level = c4.selectbox("KYC", ["FULL", "MIN", "VIDEO"])

        st.markdown("**Customer profile**")
        c1, c2, c3, c4 = st.columns(4)
        age = c1.slider("Age", 18, 80, 32)
        income = c2.number_input("Annual income (INR)", min_value=0.0, value=600_000.0,
                                  step=50_000.0)
        credit_score = c3.slider("Credit score", 300, 900, 720)
        tenure_months = c4.slider("Tenure (months)", 0, 240, 24)

        # finance / insurance extras
        with st.expander("Finance extras (loan / trade)"):
            stated_income = st.number_input("Stated income", value=0.0)
            bureau_income = st.number_input("Bureau income", value=0.0)
            wash_trade_ratio = st.slider("Wash-trade ratio", 0.0, 1.0, 0.0)
            thin_file = st.checkbox("Thin credit file")

        with st.expander("Insurance extras (claim)"):
            sum_insured = st.number_input("Sum insured", value=0.0, step=100_000.0)
            claim_to_si_ratio = st.slider("Claim to SI ratio", 0.0, 1.0, 0.0)
            days_since_policy = st.number_input("Days since policy start",
                                                  min_value=0, value=180)
            duplicate_flag = st.checkbox("Duplicate claim?")
            low_impact_high_injury = st.checkbox("Low-impact, high-injury")

        submitted = st.form_submit_button("Score transaction", type="primary")

    if not submitted:
        return

    payload = {
        "txn_id": f"TXN_LIVE_{datetime.utcnow().timestamp():.0f}",
        "customer_id": "CUST_DEMO",
        "timestamp": datetime.utcnow(),
        "domain": domain,
        "amount": amount,
        "txn_type": txn_type,
        "merchant_category": merchant_category,
        "age": age,
        "income_inr": income,
        "credit_score": credit_score,
        "tenure_months": tenure_months,
        "kyc_level": kyc_level,
        "home_city": home_city,
        "city": city,
        "is_foreign": is_foreign,
        "device_type": device_type,
        "device_id": "DEV_LIVE",
        "is_new_device": is_new_device,
        "is_new_beneficiary": is_new_beneficiary,
        "card_network": "VISA",
        "card_present": card_present,
        "card_entry_mode": "ECOM",
        "auth_method": auth_method,
        "ip_country": "IN" if not is_foreign else "AE",
        "hour": hour,
        "is_weekend": False,
        "stated_income": stated_income,
        "bureau_income": bureau_income,
        "thin_file": thin_file,
        "wash_trade_ratio": wash_trade_ratio,
        "off_hours": (hour < 9 or hour > 18),
        "sum_insured": sum_insured,
        "claim_to_si_ratio": claim_to_si_ratio,
        "days_since_policy_start": days_since_policy,
        "hospital_tier": "TIER_A",
        "provider_repeat_count": 0,
        "doctor_repeat_count": 0,
        "duplicate_claim_flag": duplicate_flag,
        "low_impact_high_injury": low_impact_high_injury,
    }
    df = pd.DataFrame([payload])
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    X = engineer.transform(df)
    risk = model.risk_score(X).iloc[0]

    proba = float(risk["fraud_probability"])
    rscore = float(risk["risk_score"])
    band = str(risk["risk_band"])
    decision = "BLOCK" if proba >= model.threshold_ else (
        "REVIEW" if band in {"HIGH", "CRITICAL"} else "ALLOW")

    st.divider()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Fraud probability", f"{proba:.4f}")
    c2.metric("Risk score (0-100)", f"{rscore:.1f}")
    c3.metric("Risk band", band)
    color = {"BLOCK": "#dc2626", "REVIEW": "#f59e0b", "ALLOW": "#16a34a"}[decision]
    c4.markdown(
        f"<div style='background:{color};padding:14px;border-radius:8px;"
        f"text-align:center;color:white;font-weight:700;font-size:22px;'>"
        f"{decision}</div>",
        unsafe_allow_html=True,
    )

    if explainer is not None:
        with st.spinner("Computing SHAP explanation ..."):
            try:
                exp = explainer.explain_one(X, top_k=8)
            except Exception as e:                       # noqa: BLE001
                st.error(f"Explanation failed: {e}")
                return

        st.subheader("Why was this flagged?")
        if exp["reasons"]:
            for r in exp["reasons"]:
                st.markdown(f"-   {r}")
        else:
            st.info("Top features did not strongly push toward fraud.")

        st.subheader("Top contributing features")
        feat_df = pd.DataFrame(exp["top_features"])
        feat_df["impact"] = feat_df["shap_contribution"].apply(
            lambda x: f"{'⬆️' if x > 0 else '⬇️'} {abs(x):.4f}")
        st.dataframe(
            feat_df[["human", "value", "direction", "impact"]],
            use_container_width=True, hide_index=True,
        )


# --------------------------------------------------------------------------- #
# Page 3 - Batch analysis
# --------------------------------------------------------------------------- #

def page_batch_analysis() -> None:
    st.title("📊 Batch Analysis")
    st.caption("Upload transactions and get a portfolio-level risk view.")

    if model is None or engineer is None:
        st.warning("Model not loaded.")
        return

    uploaded = st.file_uploader("Upload a CSV with transaction rows",
                                 type=["csv", "parquet"])

    df: pd.DataFrame | None = None
    if uploaded is not None:
        if uploaded.name.endswith(".parquet"):
            df = pd.read_parquet(uploaded)
        else:
            df = pd.read_csv(uploaded)
    elif st.button("Use built-in sample (background set)"):
        if background is not None:
            df = background.copy()

    if df is None:
        st.info("Upload a CSV or click the sample button above to begin.")
        return

    st.success(f"Loaded {len(df):,} rows.")

    # If raw txn columns supplied, run engineer; if already engineered features,
    # skip transformation
    try:
        if "amount" in df.columns and "domain" in df.columns:
            X = engineer.transform(df)
        else:
            X = df.reindex(columns=model.feature_names_, fill_value=0.0)
        risk = model.risk_score(X)
    except Exception as e:                              # noqa: BLE001
        st.error(f"Scoring failed: {e}")
        return

    df_out = pd.concat([df.reset_index(drop=True),
                         risk.reset_index(drop=True)], axis=1)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Transactions", f"{len(df_out):,}")
    c2.metric("BLOCK rate", fmt_pct((df_out["decision"] == "BLOCK").mean()))
    c3.metric("Mean risk score", f"{df_out['risk_score'].mean():.1f}")
    c4.metric("CRITICAL count", int((df_out["risk_band"] == "CRITICAL").sum()))

    st.subheader("Risk band distribution")
    band_counts = df_out["risk_band"].value_counts().reindex(
        ["LOW", "MEDIUM", "HIGH", "CRITICAL"], fill_value=0)
    st.bar_chart(band_counts)

    st.subheader("Top 50 risky transactions")
    cols_to_show = [c for c in [
        "txn_id", "domain", "txn_type", "amount", "city",
        "fraud_probability", "risk_score", "risk_band", "decision",
    ] if c in df_out.columns]
    st.dataframe(
        df_out.sort_values("fraud_probability", ascending=False).head(50)[cols_to_show],
        use_container_width=True, hide_index=True,
    )

    st.download_button(
        "Download scored CSV",
        df_out.to_csv(index=False).encode(),
        file_name="scored_transactions.csv",
        mime="text/csv",
    )


# --------------------------------------------------------------------------- #
# Page 4 - Explainability
# --------------------------------------------------------------------------- #

def page_explainability() -> None:
    st.title("🔍 Model Explainability")

    if model is None:
        st.warning("Model not loaded.")
        return

    if explainer is None or background is None:
        st.info("Background set not available; showing fallback importance only.")

    st.subheader("Global feature importance (mean |SHAP|)")
    if explainer is not None and background is not None:
        with st.spinner("Computing global importance ..."):
            try:
                gi = explainer.global_importance(background, top_k=25)
            except Exception as e:                      # noqa: BLE001
                st.error(f"Global importance failed: {e}")
                gi = pd.DataFrame()
        if not gi.empty:
            st.bar_chart(gi.set_index("human")["mean_abs_shap"])
            st.dataframe(gi, use_container_width=True, hide_index=True)

    if report is not None:
        if "metrics_by_domain" in report:
            st.subheader("Per-domain performance")
            st.dataframe(pd.DataFrame(report["metrics_by_domain"]).T,
                         use_container_width=True)
        if "recall_by_typology" in report:
            st.subheader("Per-typology recall")
            tp = pd.DataFrame(report["recall_by_typology"]).T.sort_values(
                "recall", ascending=False)
            st.dataframe(tp, use_container_width=True)
        if "lift" in report:
            st.subheader("Lift @ k")
            st.dataframe(pd.DataFrame(report["lift"]).T,
                         use_container_width=True)


# --------------------------------------------------------------------------- #
# Page 5 - Monitoring (drift / decision log)
# --------------------------------------------------------------------------- #

def page_monitoring() -> None:
    st.title("📈 Monitoring")

    if model is None or background is None:
        st.warning("Need a trained model + background sample.")
        return

    st.caption("Score-distribution drift hint using PSI vs the background set.")
    uploaded = st.file_uploader("Upload current-period transactions (CSV)",
                                  type=["csv"])
    if uploaded is None:
        st.info("Upload a recent batch to compute PSI.")
        return

    new_df = pd.read_csv(uploaded)
    try:
        X_new = engineer.transform(new_df)
        new_scores = model.predict_proba(X_new)[:, 1]
        bg_scores = model.predict_proba(background)[:, 1]
    except Exception as e:                              # noqa: BLE001
        st.error(f"Scoring failed: {e}")
        return

    psi = _population_stability_index(bg_scores, new_scores, bins=10)
    st.metric("PSI", f"{psi:.4f}",
              help="<0.1 stable | 0.1-0.25 moderate | >0.25 significant drift")
    if psi >= 0.25:
        st.error("Significant drift detected - investigate.")
    elif psi >= 0.10:
        st.warning("Moderate drift - keep watching.")
    else:
        st.success("Score distribution looks stable.")

    st.subheader("Score histograms")
    hist_df = pd.DataFrame({
        "score": np.concatenate([bg_scores, new_scores]),
        "period": (["baseline"] * len(bg_scores)) + (["current"] * len(new_scores)),
    })
    st.bar_chart(
        hist_df.assign(bin=pd.cut(hist_df["score"], bins=20).astype(str))
               .groupby(["bin", "period"]).size().unstack(fill_value=0)
    )


def _population_stability_index(expected: np.ndarray, actual: np.ndarray,
                                  bins: int = 10) -> float:
    breaks = np.linspace(0, 1, bins + 1)
    e, _ = np.histogram(expected, bins=breaks)
    a, _ = np.histogram(actual, bins=breaks)
    e_pct = e / max(e.sum(), 1)
    a_pct = a / max(a.sum(), 1)
    e_pct = np.where(e_pct == 0, 1e-6, e_pct)
    a_pct = np.where(a_pct == 0, 1e-6, a_pct)
    return float(np.sum((a_pct - e_pct) * np.log(a_pct / e_pct)))


# --------------------------------------------------------------------------- #
# Router
# --------------------------------------------------------------------------- #

PAGES = {
    "Overview": page_overview,
    "Live Scoring": page_live_scoring,
    "Batch Analysis": page_batch_analysis,
    "Model Explainability": page_explainability,
    "Monitoring": page_monitoring,
}

PAGES[PAGE]()
