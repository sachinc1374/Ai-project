"""Feature-engineering invariants."""

import numpy as np

from src.data import (BankingFraudGenerator, FinanceFraudGenerator,
                       InsuranceFraudGenerator, UnifiedFraudDataset)
from src.features import FraudFeatureEngineer


def _make_df():
    return UnifiedFraudDataset(
        banking=BankingFraudGenerator(n_customers=200, n_transactions=2_000, seed=1),
        finance=FinanceFraudGenerator(n_records=500, seed=2),
        insurance=InsuranceFraudGenerator(n_records=400, seed=3),
    ).generate()


def test_engineer_fit_transform_shape_consistent():
    df = _make_df()
    eng = FraudFeatureEngineer()
    X = eng.fit_transform(df)
    assert X.shape[0] == df.shape[0]
    assert X.shape[1] > 30                                # rich feature set
    assert not np.isnan(X.values).any()
    assert not np.isinf(X.values).any()


def test_transform_one_compatible_with_train_columns():
    df = _make_df()
    eng = FraudFeatureEngineer().fit(df)
    sample = df.iloc[[0]].to_dict(orient="records")[0]
    X1 = eng.transform_one(sample)
    X_full = eng.transform(df.head(1))
    assert list(X1.columns) == list(X_full.columns)


def test_idempotent_transform():
    df = _make_df()
    eng = FraudFeatureEngineer().fit(df)
    a = eng.transform(df.head(50))
    b = eng.transform(df.head(50))
    np.testing.assert_array_almost_equal(a.values, b.values)
