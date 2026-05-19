"""Sanity tests for the synthetic data generators."""

import pandas as pd

from src.data import (
    BankingFraudGenerator,
    FinanceFraudGenerator,
    InsuranceFraudGenerator,
    UnifiedFraudDataset,
)


def test_banking_generator_shape_and_fraud():
    gen = BankingFraudGenerator(n_customers=200, n_transactions=2_000, seed=1)
    df = gen.generate()
    assert len(df) == 2_000
    assert {"is_fraud", "fraud_typology", "amount", "domain"} <= set(df.columns)
    assert (df["domain"] == "BANKING").all()
    assert df["is_fraud"].nunique() == 2
    assert df["amount"].min() >= 0
    # fraud rate should be roughly in the 0.005 - 0.05 band
    assert 0.001 < df["is_fraud"].mean() < 0.10


def test_finance_generator():
    gen = FinanceFraudGenerator(n_records=1_000, seed=2)
    df = gen.generate()
    assert len(df) == 1_000
    assert (df["domain"] == "FINANCE").all()
    assert df["is_fraud"].sum() > 0
    assert {"stated_income", "bureau_income", "wash_trade_ratio"} <= set(df.columns)


def test_insurance_generator():
    gen = InsuranceFraudGenerator(n_records=1_000, seed=3)
    df = gen.generate()
    assert len(df) == 1_000
    assert (df["domain"] == "INSURANCE").all()
    assert {"sum_insured", "claim_to_si_ratio",
            "days_since_policy_start"} <= set(df.columns)


def test_unified_dataset_harmonised_schema():
    ds = UnifiedFraudDataset(
        banking=BankingFraudGenerator(n_customers=100, n_transactions=500, seed=1),
        finance=FinanceFraudGenerator(n_records=300, seed=2),
        insurance=InsuranceFraudGenerator(n_records=200, seed=3),
    )
    df = ds.generate()
    # all three domains present
    assert set(df["domain"].unique()) == {"BANKING", "FINANCE", "INSURANCE"}
    # no NaN in shared columns
    for col in ["amount", "is_fraud", "domain", "is_foreign", "auth_method",
                "claim_to_si_ratio"]:
        assert df[col].isna().sum() == 0, f"NaN found in {col}"
    # sorted by timestamp
    assert df["timestamp"].is_monotonic_increasing
