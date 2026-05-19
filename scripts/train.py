"""
End-to-end training script.

Usage
-----
    python -m scripts.train                    # default (medium dataset)
    python -m scripts.train --quick            # tiny dataset (smoke test)
    python -m scripts.train --large            # full ~300k rows
    python -m scripts.train --seed 7

Outputs
-------
    artifacts/models/feature_engineer.pkl
    artifacts/models/fraud_ensemble.pkl
    artifacts/models/explainer_background.parquet
    artifacts/plots/*.png
    artifacts/reports/evaluation_report.json
    data/processed/unified_dataset.parquet
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from src.data import (
    BankingFraudGenerator,
    FinanceFraudGenerator,
    InsuranceFraudGenerator,
    UnifiedFraudDataset,
)
from src.evaluation import FraudEvaluator
from src.explainability import FraudExplainer
from src.features import FraudFeatureEngineer
from src.models import CostMatrix, FraudEnsemble


# --------------------------------------------------------------------------- #
# Sizing presets
# --------------------------------------------------------------------------- #

PRESETS = {
    "quick":  dict(banking_cust=500,   banking_txn=10_000,
                    finance=3_000,      insurance=2_000),
    "medium": dict(banking_cust=2_000,  banking_txn=80_000,
                    finance=20_000,     insurance=15_000),
    "large":  dict(banking_cust=5_000,  banking_txn=200_000,
                    finance=50_000,     insurance=30_000),
}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser("train fraud ensemble")
    p.add_argument("--quick", action="store_true", help="tiny dataset, smoke test")
    p.add_argument("--large", action="store_true", help="full-sized dataset")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--no-smote", action="store_true",
                    help="disable SMOTE oversampling")
    p.add_argument("--cv", type=int, default=5, help="stacking CV folds")
    return p.parse_args()


# --------------------------------------------------------------------------- #
# Pipeline
# --------------------------------------------------------------------------- #

def main() -> None:
    args = parse_args()
    preset = "quick" if args.quick else ("large" if args.large else "medium")
    cfg = PRESETS[preset]
    print(f"\n[train] preset={preset} seed={args.seed}")

    artifacts_models = Path("artifacts/models")
    artifacts_models.mkdir(parents=True, exist_ok=True)
    Path("data/processed").mkdir(parents=True, exist_ok=True)

    # ---- 1. Generate dataset ---------------------------------------- #
    t0 = time.time()
    print("[train] generating synthetic dataset ...")
    ds = UnifiedFraudDataset(
        banking=BankingFraudGenerator(
            n_customers=cfg["banking_cust"],
            n_transactions=cfg["banking_txn"],
            seed=args.seed,
        ),
        finance=FinanceFraudGenerator(n_records=cfg["finance"], seed=args.seed),
        insurance=InsuranceFraudGenerator(
            n_records=cfg["insurance"], seed=args.seed),
    )
    df = ds.generate()
    print(f"[train]   shape={df.shape} fraud_rate={df['is_fraud'].mean():.4f} "
          f"(took {time.time() - t0:.1f}s)")
    df.to_parquet("data/processed/unified_dataset.parquet", index=False)

    # ---- 2. Train / validation / test split (time-aware) ----------- #
    df = df.sort_values("timestamp").reset_index(drop=True)
    train_df, test_df = train_test_split(
        df, test_size=0.2, stratify=df["is_fraud"], random_state=args.seed)
    train_df = train_df.sort_values("timestamp").reset_index(drop=True)
    test_df = test_df.sort_values("timestamp").reset_index(drop=True)
    print(f"[train]   train={len(train_df):,} test={len(test_df):,}")

    # ---- 3. Feature engineering ------------------------------------ #
    print("[train] fitting feature engineer ...")
    engineer = FraudFeatureEngineer()
    X_train = engineer.fit_transform(train_df)
    X_test = engineer.transform(test_df)
    y_train = train_df["is_fraud"].values
    y_test = test_df["is_fraud"].values
    print(f"[train]   features={X_train.shape[1]}")

    # ---- 4. Train ensemble ----------------------------------------- #
    print("[train] training stacked ensemble ...")
    cost_matrix = CostMatrix(fn_cost=5_000.0, fp_cost=50.0, tp_cost=25.0)
    model = FraudEnsemble(
        random_state=args.seed,
        use_smote=not args.no_smote,
        cv_folds=args.cv,
        cost_matrix=cost_matrix,
    )
    model.fit(X_train, y_train)

    # ---- 5. Evaluate on held-out test set ------------------------- #
    print("[train] evaluating on held-out test set ...")
    evaluator = FraudEvaluator(model=model, cost_matrix=cost_matrix)
    report = evaluator.evaluate(X_test, y_test, meta_df=test_df)

    print("\n=== TEST METRICS ===")
    print(f"  ROC-AUC : {report['roc_auc']:.4f}")
    print(f"  PR-AUC  : {report['pr_auc']:.4f}")
    print(f"  KS      : {report['ks_statistic']:.4f}")
    print(f"  Recall  : {report['recall']:.4f}")
    print(f"  Precision: {report['precision']:.4f}")
    print(f"  F1      : {report['f1']:.4f}")
    print(f"  Savings : INR {report['business_cost']['savings_inr']:,.0f} "
          f"({report['business_cost']['savings_pct']:.1f}%)")

    # ---- 6. Persist everything ------------------------------------ #
    print("\n[train] saving artifacts ...")
    joblib.dump(engineer, artifacts_models / "feature_engineer.pkl", compress=3)
    model.save(artifacts_models / "fraud_ensemble.pkl")

    # background sample for SHAP / dashboard / drift
    bg_size = min(2_000, len(X_train))
    bg_idx = np.random.default_rng(args.seed).choice(
        len(X_train), size=bg_size, replace=False)
    X_train.iloc[bg_idx].to_parquet(
        artifacts_models / "explainer_background.parquet", index=False)

    # global importance + plot
    print("[train] computing global feature importance ...")
    explainer = FraudExplainer(model=model).fit(X_train.iloc[bg_idx])
    gi = explainer.global_importance(
        X_train.iloc[bg_idx],
        plot_path=Path("artifacts/plots/global_importance.png"),
        top_k=25,
    )
    Path("artifacts/reports/global_importance.json").write_text(
        gi.to_json(orient="records", indent=2))

    print(f"\n[train] DONE in {time.time() - t0:.1f}s")
    print("Artifacts:")
    for p in sorted(Path("artifacts").rglob("*")):
        if p.is_file():
            print("  -", p)


if __name__ == "__main__":
    main()
