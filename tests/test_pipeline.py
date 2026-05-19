"""End-to-end smoke test - tiny dataset trains and scores."""

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.data import (BankingFraudGenerator, FinanceFraudGenerator,
                       InsuranceFraudGenerator, UnifiedFraudDataset)
from src.evaluation import FraudEvaluator
from src.features import FraudFeatureEngineer
from src.models import CostMatrix, FraudEnsemble


def test_end_to_end_smoke():
    df = UnifiedFraudDataset(
        banking=BankingFraudGenerator(n_customers=200, n_transactions=4_000, seed=1),
        finance=FinanceFraudGenerator(n_records=1_500, seed=2),
        insurance=InsuranceFraudGenerator(n_records=1_000, seed=3),
    ).generate()

    train, test = train_test_split(df, test_size=0.25,
                                     stratify=df["is_fraud"], random_state=0)
    train = train.sort_values("timestamp").reset_index(drop=True)
    test = test.sort_values("timestamp").reset_index(drop=True)

    eng = FraudFeatureEngineer()
    X_tr = eng.fit_transform(train)
    X_te = eng.transform(test)
    y_tr = train["is_fraud"].values
    y_te = test["is_fraud"].values

    model = FraudEnsemble(cv_folds=3, use_smote=False,
                            cost_matrix=CostMatrix(),
                            random_state=0)
    model.fit(X_tr, y_tr)

    proba = model.predict_proba(X_te)[:, 1]
    assert proba.shape == (len(X_te),)
    assert ((0.0 <= proba) & (proba <= 1.0)).all()

    risk = model.risk_score(X_te)
    assert {"fraud_probability", "risk_score", "risk_band",
            "decision"} <= set(risk.columns)
    assert risk["risk_band"].isin({"LOW", "MEDIUM", "HIGH", "CRITICAL"}).all()

    evaluator = FraudEvaluator(model=model, cost_matrix=CostMatrix())
    report = evaluator.evaluate(X_te, y_te, meta_df=test)
    assert report["roc_auc"] > 0.85, "ROC-AUC unexpectedly low for this setup"
    assert report["pr_auc"] > 0.30, "PR-AUC unexpectedly low for this setup"
