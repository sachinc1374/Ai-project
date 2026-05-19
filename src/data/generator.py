"""
Synthetic data generator for fraud detection across three domains:

  1. Banking         -> Card / UPI / NEFT / ATM transactions
  2. Finance         -> Loans, brokerage trades, investments
  3. Insurance       -> Motor, Health, Life claim filings

The generator injects *realistic* fraud patterns observed in production
systems (RBI, IRDAI, FinCEN typologies). Output is a unified, pandas-ready
DataFrame so a single ensemble model can learn cross-domain signals.

Fraud typologies modelled
-------------------------
Banking:
  * Account takeover  -> device + geo change + velocity burst
  * Card-not-present  -> foreign merchant, midnight, high ticket
  * Money mule        -> many small inflows then one large outflow
  * UPI scam          -> new beneficiary + unusual hour + round amount
  * ATM skimming      -> multiple withdrawals different ATMs short window

Finance:
  * Synthetic identity loan      -> thin file, high requested amount
  * Income mis-statement         -> stated income vs bureau mismatch
  * Pump-and-dump trades         -> small-cap, sudden volume, off-hours
  * Wash trading                 -> self-matching trades

Insurance:
  * Premature claim              -> claim very close to policy start
  * Inflated claim               -> claim amount >> sum insured median
  * Provider-patient nexus       -> repeat hospital + repeat doctor
  * Staged accident              -> low-impact vehicle but high body injury
  * Duplicate claim              -> same incident, multiple insurers
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import pandas as pd


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

INDIAN_CITIES = [
    "Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Kolkata",
    "Pune", "Ahmedabad", "Jaipur", "Lucknow", "Surat", "Kanpur",
    "Nagpur", "Indore", "Bhopal", "Patna", "Vadodara", "Coimbatore",
]
FOREIGN_CITIES = ["Dubai", "Singapore", "Bangkok", "Lagos", "Kyiv", "Caracas"]

CARD_NETWORKS = ["VISA", "MASTERCARD", "RUPAY", "AMEX"]
DEVICE_TYPES = ["Android", "iOS", "Web-Chrome", "Web-Safari", "Web-Firefox", "POS"]
MERCHANT_CATS = [
    "GROCERY", "FUEL", "RESTAURANT", "ECOMMERCE", "TRAVEL", "JEWELLERY",
    "ELECTRONICS", "GAMING", "CRYPTO", "FOREX", "WALLET_LOAD", "UTILITY",
]
LOAN_PURPOSES = ["HOME", "AUTO", "PERSONAL", "EDUCATION", "BUSINESS", "GOLD"]
INSURANCE_LINES = ["MOTOR", "HEALTH", "LIFE", "TRAVEL"]
HOSPITAL_TIERS = ["TIER_A", "TIER_B", "TIER_C", "UNLISTED"]


def _stable_id(prefix: str, seed_value: str) -> str:
    h = hashlib.sha1(seed_value.encode()).hexdigest()[:10].upper()
    return f"{prefix}_{h}"


def _round_amount(rng: np.random.Generator, value: float) -> float:
    """Round-numbers occur disproportionately in fraud (e.g., exactly 50000)."""
    if rng.random() < 0.6:
        return float(int(value / 1000) * 1000)
    return round(float(value), 2)


# --------------------------------------------------------------------------- #
# Banking generator
# --------------------------------------------------------------------------- #

@dataclass
class BankingFraudGenerator:
    """Generate banking transactions (cards, UPI, NEFT, ATM)."""

    n_customers: int = 5_000
    n_transactions: int = 200_000
    fraud_rate: float = 0.012          # ~1.2% (realistic for cards)
    start_date: str = "2024-01-01"
    seed: int = 42
    rng: np.random.Generator = field(init=False)

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.seed)

    # -- customer base --------------------------------------------------- #
    def _build_customers(self) -> pd.DataFrame:
        rng = self.rng
        n = self.n_customers
        df = pd.DataFrame({
            "customer_id": [_stable_id("CUST", str(i)) for i in range(n)],
            "age": rng.integers(18, 75, n),
            "income_inr": rng.lognormal(mean=12.5, sigma=0.6, size=n).round(2),
            "home_city": rng.choice(INDIAN_CITIES, n),
            "tenure_months": rng.integers(1, 240, n),
            "credit_score": rng.normal(720, 70, n).clip(300, 900).astype(int),
            "kyc_level": rng.choice(["FULL", "MIN", "VIDEO"], n, p=[0.7, 0.2, 0.1]),
        })
        return df

    # -- single legitimate transaction ----------------------------------- #
    def _legit_txn(self, cust: pd.Series, ts: datetime) -> dict:
        rng = self.rng
        amount = float(np.clip(rng.lognormal(6.5, 1.0), 50, 0.05 * cust["income_inr"]))
        return {
            "txn_type": rng.choice(["CARD_POS", "CARD_CNP", "UPI", "NEFT", "ATM"],
                                    p=[0.30, 0.18, 0.40, 0.07, 0.05]),
            "amount": _round_amount(rng, amount),
            "merchant_category": rng.choice(MERCHANT_CATS),
            "city": cust["home_city"] if rng.random() < 0.85
                    else rng.choice(INDIAN_CITIES),
            "is_foreign": False,
            "device_type": rng.choice(DEVICE_TYPES, p=[0.35, 0.25, 0.15, 0.1, 0.1, 0.05]),
            "device_id": _stable_id("DEV", cust["customer_id"]),
            "is_new_device": rng.random() < 0.04,
            "is_new_beneficiary": rng.random() < 0.07,
            "card_network": rng.choice(CARD_NETWORKS),
            "card_present": rng.random() < 0.45,
            "card_entry_mode": rng.choice(["CHIP", "MAGSTRIPE", "CONTACTLESS", "ECOM"]),
            "auth_method": rng.choice(["PIN", "OTP", "BIOMETRIC", "3DS", "NONE"]),
            "ip_country": "IN",
            "hour": ts.hour,
            "is_weekend": ts.weekday() >= 5,
            "is_fraud": 0,
            "fraud_typology": "NONE",
        }

    # -- fraudulent transaction ----------------------------------------- #
    def _fraud_txn(self, cust: pd.Series, ts: datetime) -> dict:
        rng = self.rng
        typology = rng.choice(
            ["ATO", "CNP", "MULE", "UPI_SCAM", "ATM_SKIM"],
            p=[0.25, 0.30, 0.15, 0.20, 0.10],
        )

        base = self._legit_txn(cust, ts)
        base["is_fraud"] = 1
        base["fraud_typology"] = typology

        if typology == "ATO":  # account takeover
            base["device_type"] = rng.choice(DEVICE_TYPES)
            base["is_new_device"] = True
            base["city"] = rng.choice(INDIAN_CITIES)
            base["amount"] = _round_amount(rng, rng.uniform(50_000, 500_000))
            base["auth_method"] = rng.choice(["OTP", "NONE"], p=[0.4, 0.6])
            base["hour"] = int(rng.choice([1, 2, 3, 4]))

        elif typology == "CNP":  # card-not-present
            base["txn_type"] = "CARD_CNP"
            base["card_present"] = False
            base["is_foreign"] = rng.random() < 0.6
            base["city"] = rng.choice(FOREIGN_CITIES) if base["is_foreign"] \
                           else rng.choice(INDIAN_CITIES)
            base["ip_country"] = rng.choice(["NG", "RU", "UA", "CN"]) \
                if base["is_foreign"] else "IN"
            base["merchant_category"] = rng.choice(["JEWELLERY", "ELECTRONICS",
                                                     "CRYPTO", "FOREX", "GAMING"])
            base["amount"] = _round_amount(rng, rng.uniform(30_000, 300_000))
            base["card_entry_mode"] = "ECOM"

        elif typology == "MULE":
            base["txn_type"] = rng.choice(["UPI", "NEFT"])
            base["amount"] = _round_amount(rng, rng.uniform(40_000, 200_000))
            base["is_new_beneficiary"] = True
            base["merchant_category"] = "WALLET_LOAD"

        elif typology == "UPI_SCAM":
            base["txn_type"] = "UPI"
            base["is_new_beneficiary"] = True
            base["amount"] = _round_amount(rng, rng.uniform(10_000, 100_000))
            base["hour"] = int(rng.choice([22, 23, 0, 1]))
            base["auth_method"] = "OTP"

        elif typology == "ATM_SKIM":
            base["txn_type"] = "ATM"
            base["card_entry_mode"] = "MAGSTRIPE"
            base["amount"] = _round_amount(rng, rng.uniform(20_000, 50_000))
            base["city"] = rng.choice(INDIAN_CITIES)

        return base

    def generate(self) -> pd.DataFrame:
        rng = self.rng
        customers = self._build_customers()
        start = pd.to_datetime(self.start_date)

        rows = []
        cust_idx = rng.integers(0, len(customers), self.n_transactions)
        seconds = rng.integers(0, 60 * 60 * 24 * 365, self.n_transactions)
        is_fraud_flags = rng.random(self.n_transactions) < self.fraud_rate

        for i in range(self.n_transactions):
            cust = customers.iloc[int(cust_idx[i])]
            ts = start + timedelta(seconds=int(seconds[i]))
            txn = self._fraud_txn(cust, ts) if is_fraud_flags[i] \
                  else self._legit_txn(cust, ts)
            txn.update({
                "txn_id": _stable_id("TXN", f"{i}-{cust['customer_id']}"),
                "customer_id": cust["customer_id"],
                "timestamp": ts,
                "domain": "BANKING",
                "age": int(cust["age"]),
                "income_inr": float(cust["income_inr"]),
                "credit_score": int(cust["credit_score"]),
                "tenure_months": int(cust["tenure_months"]),
                "kyc_level": cust["kyc_level"],
                "home_city": cust["home_city"],
            })
            rows.append(txn)

        df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
        return df


# --------------------------------------------------------------------------- #
# Finance generator (loans + brokerage)
# --------------------------------------------------------------------------- #

@dataclass
class FinanceFraudGenerator:
    n_records: int = 50_000
    fraud_rate: float = 0.04
    seed: int = 7
    rng: np.random.Generator = field(init=False)

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.seed)

    def _legit(self, ts: datetime) -> dict:
        rng = self.rng
        is_loan = rng.random() < 0.55
        if is_loan:
            stated_income = float(rng.lognormal(13.0, 0.5))
            bureau_income = stated_income * rng.uniform(0.85, 1.15)
            req_amount = stated_income * rng.uniform(0.5, 4.0)
            return {
                "txn_type": "LOAN",
                "merchant_category": rng.choice(LOAN_PURPOSES),
                "amount": _round_amount(rng, req_amount),
                "stated_income": stated_income,
                "bureau_income": bureau_income,
                "credit_score": int(np.clip(rng.normal(740, 60), 300, 900)),
                "thin_file": False,
                "wash_trade_ratio": 0.0,
                "off_hours": ts.hour < 9 or ts.hour > 18,
                "city": rng.choice(INDIAN_CITIES),
                "is_foreign": False,
                "device_type": rng.choice(DEVICE_TYPES),
                "device_id": _stable_id("DEV", str(uuid.uuid4())),
                "is_new_device": rng.random() < 0.05,
                "is_new_beneficiary": False,
                "card_network": "NA",
                "card_present": False,
                "card_entry_mode": "NA",
                "auth_method": "OTP",
                "ip_country": "IN",
                "is_fraud": 0,
                "fraud_typology": "NONE",
            }

        # brokerage
        return {
            "txn_type": "TRADE",
            "merchant_category": rng.choice(["EQUITY", "FNO", "MF", "ETF"]),
            "amount": _round_amount(rng, rng.lognormal(10.5, 1.2)),
            "stated_income": 0.0,
            "bureau_income": 0.0,
            "credit_score": int(rng.normal(720, 60)),
            "thin_file": False,
            "wash_trade_ratio": float(rng.uniform(0, 0.05)),
            "off_hours": ts.hour < 9 or ts.hour > 16,
            "city": rng.choice(INDIAN_CITIES),
            "is_foreign": False,
            "device_type": rng.choice(DEVICE_TYPES),
            "device_id": _stable_id("DEV", str(uuid.uuid4())),
            "is_new_device": rng.random() < 0.05,
            "is_new_beneficiary": False,
            "card_network": "NA",
            "card_present": False,
            "card_entry_mode": "NA",
            "auth_method": "TPIN",
            "ip_country": "IN",
            "is_fraud": 0,
            "fraud_typology": "NONE",
        }

    def _fraud(self, ts: datetime) -> dict:
        rng = self.rng
        typology = rng.choice(
            ["SYN_ID_LOAN", "INCOME_LIE", "PUMP_DUMP", "WASH_TRADE"],
            p=[0.35, 0.30, 0.20, 0.15],
        )
        base = self._legit(ts)
        base["is_fraud"] = 1
        base["fraud_typology"] = typology

        if typology == "SYN_ID_LOAN":
            base["txn_type"] = "LOAN"
            base["thin_file"] = True
            base["credit_score"] = int(rng.integers(680, 760))  # too perfect
            base["amount"] = _round_amount(rng, rng.uniform(500_000, 5_000_000))
            base["stated_income"] = float(rng.uniform(1_500_000, 4_000_000))
            base["bureau_income"] = base["stated_income"] * rng.uniform(0.1, 0.4)

        elif typology == "INCOME_LIE":
            base["txn_type"] = "LOAN"
            base["stated_income"] = float(rng.uniform(2_000_000, 6_000_000))
            base["bureau_income"] = base["stated_income"] * rng.uniform(0.2, 0.5)
            base["amount"] = _round_amount(rng, base["stated_income"] * rng.uniform(2, 5))

        elif typology == "PUMP_DUMP":
            base["txn_type"] = "TRADE"
            base["merchant_category"] = "EQUITY"
            base["amount"] = _round_amount(rng, rng.uniform(500_000, 5_000_000))
            base["off_hours"] = True

        elif typology == "WASH_TRADE":
            base["txn_type"] = "TRADE"
            base["wash_trade_ratio"] = float(rng.uniform(0.4, 0.95))

        return base

    def generate(self) -> pd.DataFrame:
        rng = self.rng
        rows = []
        start = pd.to_datetime("2024-01-01")
        for i in range(self.n_records):
            ts = start + timedelta(seconds=int(rng.integers(0, 60 * 60 * 24 * 365)))
            row = self._fraud(ts) if rng.random() < self.fraud_rate else self._legit(ts)
            row.update({
                "txn_id": _stable_id("FIN", str(i)),
                "customer_id": _stable_id("CUST", str(rng.integers(0, 5000))),
                "timestamp": ts,
                "domain": "FINANCE",
                "hour": ts.hour,
                "is_weekend": ts.weekday() >= 5,
                "age": int(rng.integers(21, 70)),
                "income_inr": float(row.get("stated_income") or rng.lognormal(12.5, 0.6)),
                "tenure_months": int(rng.integers(1, 200)),
                "kyc_level": rng.choice(["FULL", "MIN", "VIDEO"]),
                "home_city": row["city"],
            })
            rows.append(row)
        return pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Insurance generator
# --------------------------------------------------------------------------- #

@dataclass
class InsuranceFraudGenerator:
    n_records: int = 30_000
    fraud_rate: float = 0.08          # insurance fraud rate is higher
    seed: int = 99
    rng: np.random.Generator = field(init=False)

    def __post_init__(self) -> None:
        self.rng = np.random.default_rng(self.seed)

    def _legit(self, ts: datetime) -> dict:
        rng = self.rng
        line = rng.choice(INSURANCE_LINES, p=[0.35, 0.40, 0.20, 0.05])
        sum_insured = float(rng.choice([100_000, 300_000, 500_000, 1_000_000,
                                         2_500_000, 5_000_000]))
        claim_pct = float(rng.beta(2, 5))                # mostly small
        days_since_policy = int(rng.integers(60, 1500))
        return {
            "txn_type": "CLAIM",
            "merchant_category": line,
            "amount": _round_amount(rng, sum_insured * claim_pct),
            "sum_insured": sum_insured,
            "claim_to_si_ratio": claim_pct,
            "days_since_policy_start": days_since_policy,
            "hospital_tier": rng.choice(HOSPITAL_TIERS, p=[0.4, 0.3, 0.2, 0.1]),
            "provider_repeat_count": int(rng.integers(0, 3)),
            "doctor_repeat_count": int(rng.integers(0, 3)),
            "duplicate_claim_flag": False,
            "low_impact_high_injury": False,
            "city": rng.choice(INDIAN_CITIES),
            "is_foreign": False,
            "device_type": rng.choice(DEVICE_TYPES),
            "device_id": _stable_id("DEV", str(uuid.uuid4())),
            "is_new_device": rng.random() < 0.1,
            "is_new_beneficiary": False,
            "card_network": "NA",
            "card_present": False,
            "card_entry_mode": "NA",
            "auth_method": "OTP",
            "ip_country": "IN",
            "stated_income": 0.0,
            "bureau_income": 0.0,
            "credit_score": int(rng.normal(720, 60)),
            "thin_file": False,
            "wash_trade_ratio": 0.0,
            "off_hours": False,
            "is_fraud": 0,
            "fraud_typology": "NONE",
        }

    def _fraud(self, ts: datetime) -> dict:
        rng = self.rng
        typology = rng.choice(
            ["PREMATURE", "INFLATED", "NEXUS", "STAGED", "DUPLICATE"],
            p=[0.20, 0.30, 0.20, 0.15, 0.15],
        )
        base = self._legit(ts)
        base["is_fraud"] = 1
        base["fraud_typology"] = typology

        if typology == "PREMATURE":
            base["days_since_policy_start"] = int(rng.integers(2, 45))
            base["claim_to_si_ratio"] = float(rng.uniform(0.5, 0.95))
            base["amount"] = _round_amount(rng, base["sum_insured"] *
                                            base["claim_to_si_ratio"])

        elif typology == "INFLATED":
            base["claim_to_si_ratio"] = float(rng.uniform(0.85, 1.0))
            base["amount"] = _round_amount(rng, base["sum_insured"] *
                                            base["claim_to_si_ratio"])
            base["hospital_tier"] = "UNLISTED"

        elif typology == "NEXUS":
            base["provider_repeat_count"] = int(rng.integers(8, 30))
            base["doctor_repeat_count"] = int(rng.integers(8, 30))
            base["hospital_tier"] = rng.choice(["TIER_C", "UNLISTED"])

        elif typology == "STAGED":
            base["merchant_category"] = "MOTOR"
            base["low_impact_high_injury"] = True
            base["claim_to_si_ratio"] = float(rng.uniform(0.6, 0.95))
            base["amount"] = _round_amount(rng, base["sum_insured"] *
                                            base["claim_to_si_ratio"])

        elif typology == "DUPLICATE":
            base["duplicate_claim_flag"] = True
            base["claim_to_si_ratio"] = float(rng.uniform(0.4, 0.9))
            base["amount"] = _round_amount(rng, base["sum_insured"] *
                                            base["claim_to_si_ratio"])
        return base

    def generate(self) -> pd.DataFrame:
        rng = self.rng
        rows = []
        start = pd.to_datetime("2024-01-01")
        for i in range(self.n_records):
            ts = start + timedelta(seconds=int(rng.integers(0, 60 * 60 * 24 * 365)))
            row = self._fraud(ts) if rng.random() < self.fraud_rate else self._legit(ts)
            row.update({
                "txn_id": _stable_id("INS", str(i)),
                "customer_id": _stable_id("CUST", str(rng.integers(0, 5000))),
                "timestamp": ts,
                "domain": "INSURANCE",
                "hour": ts.hour,
                "is_weekend": ts.weekday() >= 5,
                "age": int(rng.integers(18, 80)),
                "income_inr": float(rng.lognormal(12.5, 0.6)),
                "tenure_months": int(rng.integers(1, 240)),
                "kyc_level": rng.choice(["FULL", "MIN", "VIDEO"]),
                "home_city": row["city"],
            })
            rows.append(row)
        return pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Unified facade
# --------------------------------------------------------------------------- #

@dataclass
class UnifiedFraudDataset:
    """Combine banking + finance + insurance into a single DataFrame.

    The schema is the *union* of the three; missing values are filled with
    sensible defaults so a single ensemble model can be trained.
    """

    banking: Optional[BankingFraudGenerator] = None
    finance: Optional[FinanceFraudGenerator] = None
    insurance: Optional[InsuranceFraudGenerator] = None

    def generate(self) -> pd.DataFrame:
        frames = []
        if self.banking is not None:
            frames.append(self.banking.generate())
        if self.finance is not None:
            frames.append(self.finance.generate())
        if self.insurance is not None:
            frames.append(self.insurance.generate())

        if not frames:
            raise ValueError("At least one generator must be supplied.")

        df = pd.concat(frames, ignore_index=True, sort=False)

        # ---- harmonise schema -----------------------------------------
        defaults = {
            "is_foreign": False,
            "is_new_device": False,
            "is_new_beneficiary": False,
            "card_present": False,
            "card_network": "NA",
            "card_entry_mode": "NA",
            "auth_method": "NA",
            "ip_country": "IN",
            "stated_income": 0.0,
            "bureau_income": 0.0,
            "thin_file": False,
            "wash_trade_ratio": 0.0,
            "off_hours": False,
            "sum_insured": 0.0,
            "claim_to_si_ratio": 0.0,
            "days_since_policy_start": 0,
            "hospital_tier": "NA",
            "provider_repeat_count": 0,
            "doctor_repeat_count": 0,
            "duplicate_claim_flag": False,
            "low_impact_high_injury": False,
        }
        for col, default in defaults.items():
            if col not in df.columns:
                df[col] = default
            else:
                df[col] = df[col].fillna(default)

        df = df.sort_values("timestamp").reset_index(drop=True)
        return df


# --------------------------------------------------------------------------- #
# CLI entry-point
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    ds = UnifiedFraudDataset(
        banking=BankingFraudGenerator(n_customers=2_000, n_transactions=80_000),
        finance=FinanceFraudGenerator(n_records=20_000),
        insurance=InsuranceFraudGenerator(n_records=15_000),
    )
    df = ds.generate()
    print(df.shape, "fraud rate =", df["is_fraud"].mean().round(4))
    print(df["fraud_typology"].value_counts().head(20))
