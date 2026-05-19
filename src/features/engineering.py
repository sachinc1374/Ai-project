"""
Feature engineering for fraud detection.

Why a custom engineer (and not just sklearn pipelines)?
-------------------------------------------------------
Fraud signals come from temporal context. A single transaction in isolation
is rarely diagnostic; the *pattern across recent transactions* is. So we
need stateful features (velocity, recency, deviation from customer baseline)
that ColumnTransformer alone cannot produce.

This module exposes one class, FraudFeatureEngineer, which:

  * computes per-customer aggregates (mean, std, count) from the training set
  * adds velocity features over rolling windows (1h / 24h / 7d)
  * adds behavioural deviation features (z-score of amount vs customer mean,
    new device flag vs known-device set, geo deviation)
  * adds temporal features (hour-of-day, day-of-week, business-hour flag)
  * adds domain-specific risk scores (insurance claim/SI ratio bins,
    finance income mismatch ratio, banking auth-strength score)
  * one-hot encodes low-cardinality categoricals and target-encodes
    high-cardinality ones (with smoothing) to avoid leakage.

The class is fit on training data only. Transform is pure and side-effect
free, so it is safe to reuse from the API for real-time scoring.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

import numpy as np
import pandas as pd


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

LOW_CARD_CATS: List[str] = [
    "domain", "txn_type", "merchant_category", "card_network", "card_entry_mode",
    "auth_method", "kyc_level", "device_type", "hospital_tier", "ip_country",
]

HIGH_CARD_CATS: List[str] = ["city", "home_city"]

NUMERIC_COLS: List[str] = [
    "amount", "age", "income_inr", "credit_score", "tenure_months",
    "stated_income", "bureau_income", "wash_trade_ratio",
    "sum_insured", "claim_to_si_ratio", "days_since_policy_start",
    "provider_repeat_count", "doctor_repeat_count",
    "hour",
]

BOOL_COLS: List[str] = [
    "is_foreign", "is_new_device", "is_new_beneficiary", "card_present",
    "is_weekend", "thin_file", "off_hours", "duplicate_claim_flag",
    "low_impact_high_injury",
]

# Columns NEVER fed to the model
EXCLUDE_COLS: List[str] = [
    "txn_id", "customer_id", "timestamp", "is_fraud", "fraud_typology",
    "device_id",
]


# --------------------------------------------------------------------------- #
# Engineer
# --------------------------------------------------------------------------- #

@dataclass
class FraudFeatureEngineer:
    """Stateful feature engineer.

    Parameters
    ----------
    target_smoothing : float
        Bayesian smoothing for target encoding of high-cardinality cats.
    velocity_windows : list[str]
        Pandas frequency strings, e.g. ["1H", "24H", "7D"].
    """

    target_smoothing: float = 50.0
    velocity_windows: Tuple[str, ...] = ("1H", "24H", "7D")

    # learned state (set during fit)
    _customer_stats: Dict[str, pd.DataFrame] = field(default_factory=dict)
    _city_target_enc: Dict[str, float] = field(default_factory=dict)
    _home_city_target_enc: Dict[str, float] = field(default_factory=dict)
    _global_fraud_rate: float = 0.0
    _known_devices: Dict[str, Set[str]] = field(default_factory=dict)
    _onehot_columns: List[str] = field(default_factory=list)
    _feature_names: List[str] = field(default_factory=list)
    _is_fitted: bool = False

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def fit(self, df: pd.DataFrame) -> "FraudFeatureEngineer":
        df = df.copy()
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"])

        self._global_fraud_rate = float(df["is_fraud"].mean())

        # per-customer baseline (legit transactions only -> avoid leakage of fraud)
        legit = df[df["is_fraud"] == 0]
        agg = legit.groupby("customer_id").agg(
            cust_amount_mean=("amount", "mean"),
            cust_amount_std=("amount", "std"),
            cust_txn_count=("amount", "count"),
            cust_avg_hour=("hour", "mean"),
        ).reset_index()
        agg["cust_amount_std"] = agg["cust_amount_std"].fillna(0.0)
        self._customer_stats = agg.set_index("customer_id").to_dict(orient="index")

        # target-encoding (Bayesian smoothed) for city + home_city
        self._city_target_enc = self._build_target_enc(df, "city")
        self._home_city_target_enc = self._build_target_enc(df, "home_city")

        # known devices per customer (legit only)
        self._known_devices = (
            legit.groupby("customer_id")["device_id"]
            .apply(lambda s: set(s.unique()))
            .to_dict()
        )

        # build template for one-hot columns by transforming a slice
        sample = df.head(min(len(df), 5_000)).copy()
        engineered = self._engineer_unsupervised(sample)
        encoded = pd.get_dummies(engineered[LOW_CARD_CATS].astype(str),
                                  prefix=LOW_CARD_CATS, drop_first=False)
        self._onehot_columns = list(encoded.columns)

        # final feature list (after a dry transform)
        self._is_fitted = True
        out = self.transform(df.head(min(len(df), 100)))
        self._feature_names = list(out.columns)
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        if not self._is_fitted:
            raise RuntimeError("FraudFeatureEngineer must be fit before transform.")

        df = df.copy()
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"])

        df = self._engineer_unsupervised(df)
        df = self._add_customer_baseline_features(df)
        df = self._add_velocity_features(df)
        df = self._add_target_encoded_features(df)
        df = self._add_device_features(df)

        # one-hot encode low-cardinality cats
        encoded = pd.get_dummies(df[LOW_CARD_CATS].astype(str),
                                  prefix=LOW_CARD_CATS, drop_first=False)
        # align columns with fit-time template
        for col in self._onehot_columns:
            if col not in encoded.columns:
                encoded[col] = 0
        encoded = encoded[self._onehot_columns]

        # numeric + boolean blocks
        numeric_block = df[NUMERIC_COLS].astype(float).fillna(0.0)
        bool_block = df[BOOL_COLS].astype(int)

        derived_cols = [c for c in df.columns if c.startswith(("velo_", "cust_",
                                                                  "te_", "dev_",
                                                                  "risk_", "tmp_"))]
        derived_block = df[derived_cols].astype(float).fillna(0.0)

        feature_df = pd.concat(
            [numeric_block.reset_index(drop=True),
             bool_block.reset_index(drop=True),
             derived_block.reset_index(drop=True),
             encoded.reset_index(drop=True)],
            axis=1,
        )
        feature_df = feature_df.replace([np.inf, -np.inf], 0.0).fillna(0.0)
        return feature_df

    def fit_transform(self, df: pd.DataFrame) -> pd.DataFrame:
        return self.fit(df).transform(df)

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _build_target_enc(self, df: pd.DataFrame, col: str) -> Dict[str, float]:
        global_rate = self._global_fraud_rate
        smoothing = self.target_smoothing
        agg = df.groupby(col)["is_fraud"].agg(["sum", "count"]).reset_index()
        agg["te"] = (agg["sum"] + smoothing * global_rate) / (agg["count"] + smoothing)
        return dict(zip(agg[col].astype(str), agg["te"].astype(float)))

    def _engineer_unsupervised(self, df: pd.DataFrame) -> pd.DataFrame:
        """Features that do NOT need fitted state."""
        df["tmp_log_amount"] = np.log1p(df["amount"].clip(lower=0))
        df["tmp_round_amount"] = (df["amount"] % 1000 == 0).astype(int)
        df["tmp_is_high_amount"] = (df["amount"] > 100_000).astype(int)
        df["tmp_late_night"] = ((df["hour"] >= 0) & (df["hour"] <= 5)).astype(int)
        df["tmp_business_hours"] = ((df["hour"] >= 9) & (df["hour"] <= 18)).astype(int)

        # Domain-specific risk scores
        # 1. Banking auth strength (lower = riskier)
        auth_strength = {"BIOMETRIC": 1.0, "3DS": 0.85, "PIN": 0.6,
                         "TPIN": 0.6, "OTP": 0.4, "NONE": 0.0, "NA": 0.5}
        df["risk_auth_strength"] = df["auth_method"].map(auth_strength).fillna(0.5)

        # 2. Finance income mismatch ratio
        denom = df["stated_income"].replace(0, np.nan)
        df["risk_income_mismatch"] = (
            (df["stated_income"] - df["bureau_income"]).abs() / denom
        ).fillna(0.0).clip(0, 5)

        # 3. Loan-to-income ratio
        df["risk_lti"] = (df["amount"] / denom).fillna(0.0).clip(0, 50)

        # 4. Insurance claim/SI ratio bin
        df["risk_claim_high"] = (df["claim_to_si_ratio"] > 0.8).astype(int)
        df["risk_premature_claim"] = (
            (df["days_since_policy_start"] > 0) &
            (df["days_since_policy_start"] < 60)
        ).astype(int)

        # 5. Cross-domain composite
        df["risk_velocity_proxy"] = (
            df["is_new_device"].astype(int) * 0.4
            + df["is_new_beneficiary"].astype(int) * 0.3
            + df["tmp_late_night"] * 0.3
        )
        return df

    def _add_customer_baseline_features(self, df: pd.DataFrame) -> pd.DataFrame:
        means = df["customer_id"].map(
            lambda c: self._customer_stats.get(c, {}).get("cust_amount_mean", np.nan)
        ).astype(float)
        stds = df["customer_id"].map(
            lambda c: self._customer_stats.get(c, {}).get("cust_amount_std", np.nan)
        ).astype(float)
        counts = df["customer_id"].map(
            lambda c: self._customer_stats.get(c, {}).get("cust_txn_count", 0.0)
        ).astype(float)

        df["cust_amount_mean"] = means.fillna(df["amount"].median())
        df["cust_amount_std"] = stds.fillna(df["amount"].std() or 1.0)
        df["cust_txn_count"] = counts.fillna(0.0)
        df["cust_amount_zscore"] = (
            (df["amount"] - df["cust_amount_mean"]) /
            (df["cust_amount_std"].replace(0, 1.0))
        ).clip(-10, 10)
        return df

    def _add_velocity_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Rolling counts/sums per customer over multiple windows.

        Implementation note: vectorised via pandas rolling on a sorted-by-time
        grouped frame -> O(n) per window.
        """
        if "timestamp" not in df.columns:
            return df

        df = df.sort_values(["customer_id", "timestamp"]).reset_index(drop=True)
        ts = pd.DatetimeIndex(df["timestamp"])
        df_for_roll = df[["customer_id", "amount"]].copy()
        df_for_roll.index = ts

        for window in self.velocity_windows:
            grouped = df_for_roll.groupby("customer_id", sort=False)
            cnt = grouped["amount"].rolling(window).count()
            amt = grouped["amount"].rolling(window).sum()
            cnt = cnt.reset_index(level=0, drop=True).reset_index(drop=True)
            amt = amt.reset_index(level=0, drop=True).reset_index(drop=True)
            df[f"velo_count_{window}"] = cnt.values
            df[f"velo_amount_{window}"] = amt.values
        return df

    def _add_target_encoded_features(self, df: pd.DataFrame) -> pd.DataFrame:
        df["te_city"] = df["city"].astype(str).map(self._city_target_enc).fillna(
            self._global_fraud_rate)
        df["te_home_city"] = df["home_city"].astype(str).map(
            self._home_city_target_enc).fillna(self._global_fraud_rate)
        df["te_geo_mismatch"] = (df["te_city"] - df["te_home_city"]).abs()
        return df

    def _add_device_features(self, df: pd.DataFrame) -> pd.DataFrame:
        def _is_known(row: pd.Series) -> int:
            known = self._known_devices.get(row["customer_id"], set())
            return int(row["device_id"] in known) if known else 0

        df["dev_is_known"] = df.apply(_is_known, axis=1).astype(int)
        df["dev_is_unknown"] = 1 - df["dev_is_known"]
        return df

    # ------------------------------------------------------------------ #
    # Single-row helper for the API
    # ------------------------------------------------------------------ #

    def transform_one(self, payload: dict) -> pd.DataFrame:
        """Convenience for real-time scoring of a single transaction."""
        df = pd.DataFrame([payload])
        return self.transform(df)

    @property
    def feature_names(self) -> List[str]:
        return list(self._feature_names)
