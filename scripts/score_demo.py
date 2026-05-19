"""
Quick CLI demo - score 3 sample transactions (one per domain) and print
the result + SHAP-based reasons. Useful as a smoke test after training.

    python -m scripts.score_demo
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

from src.explainability import FraudExplainer
from src.models import FraudEnsemble


SAMPLES = [
    {
        "label": "Banking - card-not-present at 2am from Lagos (likely FRAUD)",
        "payload": {
            "txn_id": "DEMO_BANK_FRAUD",
            "customer_id": "CUST_DEMO",
            "timestamp": datetime.utcnow(),
            "domain": "BANKING",
            "amount": 180_000.0,
            "txn_type": "CARD_CNP",
            "merchant_category": "ELECTRONICS",
            "age": 35, "income_inr": 800_000, "credit_score": 740,
            "tenure_months": 24, "kyc_level": "FULL",
            "home_city": "Mumbai", "city": "Lagos",
            "is_foreign": True, "device_type": "Web-Chrome",
            "device_id": "DEV_NEW", "is_new_device": True,
            "is_new_beneficiary": False, "card_network": "VISA",
            "card_present": False, "card_entry_mode": "ECOM",
            "auth_method": "OTP", "ip_country": "NG",
            "hour": 2, "is_weekend": False,
        },
    },
    {
        "label": "Finance - loan with stated income 4x bureau (likely FRAUD)",
        "payload": {
            "txn_id": "DEMO_FIN_FRAUD",
            "customer_id": "CUST_DEMO2",
            "timestamp": datetime.utcnow(),
            "domain": "FINANCE",
            "amount": 4_000_000.0,
            "txn_type": "LOAN",
            "merchant_category": "PERSONAL",
            "age": 30, "income_inr": 3_000_000, "credit_score": 720,
            "tenure_months": 6, "kyc_level": "MIN",
            "home_city": "Delhi", "city": "Delhi",
            "stated_income": 3_000_000, "bureau_income": 750_000,
            "thin_file": True, "is_new_device": True,
            "auth_method": "OTP", "hour": 23,
        },
    },
    {
        "label": "Insurance - claim 2 weeks after policy start (likely FRAUD)",
        "payload": {
            "txn_id": "DEMO_INS_FRAUD",
            "customer_id": "CUST_DEMO3",
            "timestamp": datetime.utcnow(),
            "domain": "INSURANCE",
            "amount": 450_000.0,
            "txn_type": "CLAIM",
            "merchant_category": "HEALTH",
            "age": 45, "income_inr": 600_000, "credit_score": 700,
            "tenure_months": 1, "kyc_level": "FULL",
            "home_city": "Pune", "city": "Pune",
            "sum_insured": 500_000, "claim_to_si_ratio": 0.9,
            "days_since_policy_start": 14,
            "hospital_tier": "UNLISTED",
            "provider_repeat_count": 12, "doctor_repeat_count": 9,
            "duplicate_claim_flag": False,
            "low_impact_high_injury": False,
            "auth_method": "OTP", "hour": 11,
        },
    },
    {
        "label": "Banking - normal grocery card swipe at home city (likely LEGIT)",
        "payload": {
            "txn_id": "DEMO_BANK_LEGIT",
            "customer_id": "CUST_DEMO4",
            "timestamp": datetime.utcnow(),
            "domain": "BANKING",
            "amount": 1_850.0,
            "txn_type": "CARD_POS",
            "merchant_category": "GROCERY",
            "age": 41, "income_inr": 1_200_000, "credit_score": 780,
            "tenure_months": 60, "kyc_level": "FULL",
            "home_city": "Bengaluru", "city": "Bengaluru",
            "is_foreign": False, "device_type": "POS",
            "device_id": "DEV_HOME", "is_new_device": False,
            "card_network": "VISA", "card_present": True,
            "card_entry_mode": "CHIP", "auth_method": "PIN",
            "ip_country": "IN", "hour": 19,
        },
    },
]


def main() -> None:
    art = Path("artifacts/models")
    engineer = joblib.load(art / "feature_engineer.pkl")
    model = FraudEnsemble.load(art / "fraud_ensemble.pkl")
    bg = pd.read_parquet(art / "explainer_background.parquet")
    explainer = FraudExplainer(model=model).fit(bg)

    for s in SAMPLES:
        print("\n" + "=" * 78)
        print(s["label"])
        print("=" * 78)
        df = pd.DataFrame([s["payload"]])
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        X = engineer.transform(df)
        risk = model.risk_score(X).iloc[0]
        proba = float(risk["fraud_probability"])
        print(f"  fraud_probability : {proba:.4f}")
        print(f"  risk_score        : {risk['risk_score']:.1f}")
        print(f"  risk_band         : {risk['risk_band']}")
        print(f"  decision          : {risk['decision']}")

        try:
            exp = explainer.explain_one(X, top_k=5)
            print("\n  Why?")
            for r in exp["reasons"]:
                print(f"    - {r}")
        except Exception as e:                          # noqa: BLE001
            print(f"  [explanation skipped: {e}]")


if __name__ == "__main__":
    main()
