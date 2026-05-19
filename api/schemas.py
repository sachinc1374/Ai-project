"""Pydantic v2 schemas for the fraud-detection API.

Designed to be permissive on input - banking, finance and insurance domains
share most fields but each has a few specific ones. Unknown fields are
allowed so callers can send extra context that the model ignores.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, ConfigDict


Domain = Literal["BANKING", "FINANCE", "INSURANCE"]


class TransactionRequest(BaseModel):
    """Generic transaction payload for scoring."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    # ---- core identifiers --------------------------------------------- #
    txn_id: str = Field(..., description="Unique transaction id")
    customer_id: str = Field(..., description="Customer id")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    domain: Domain = Field(..., description="BANKING / FINANCE / INSURANCE")

    # ---- monetary ----------------------------------------------------- #
    amount: float = Field(..., ge=0, description="Transaction amount in INR")
    txn_type: str = Field(..., description="CARD_POS, UPI, NEFT, LOAN, TRADE, CLAIM ...")
    merchant_category: Optional[str] = "OTHER"

    # ---- customer context -------------------------------------------- #
    age: int = Field(30, ge=0, le=120)
    income_inr: float = Field(0.0, ge=0)
    credit_score: int = Field(700, ge=300, le=900)
    tenure_months: int = Field(0, ge=0)
    kyc_level: str = "FULL"
    home_city: str = "Mumbai"

    # ---- transaction context ----------------------------------------- #
    city: str = "Mumbai"
    is_foreign: bool = False
    device_type: str = "Android"
    device_id: str = "DEV_UNKNOWN"
    is_new_device: bool = False
    is_new_beneficiary: bool = False
    card_network: Optional[str] = "NA"
    card_present: bool = False
    card_entry_mode: Optional[str] = "NA"
    auth_method: str = "OTP"
    ip_country: str = "IN"
    hour: int = Field(12, ge=0, le=23)
    is_weekend: bool = False

    # ---- finance-specific (defaults make banking/insurance work) ----- #
    stated_income: float = 0.0
    bureau_income: float = 0.0
    thin_file: bool = False
    wash_trade_ratio: float = 0.0
    off_hours: bool = False

    # ---- insurance-specific ------------------------------------------ #
    sum_insured: float = 0.0
    claim_to_si_ratio: float = 0.0
    days_since_policy_start: int = 0
    hospital_tier: str = "NA"
    provider_repeat_count: int = 0
    doctor_repeat_count: int = 0
    duplicate_claim_flag: bool = False
    low_impact_high_injury: bool = False


class TopFeature(BaseModel):
    feature: str
    human: str
    value: object
    shap_contribution: float
    direction: Literal["increases_risk", "decreases_risk"]


class ScoreResponse(BaseModel):
    txn_id: str
    fraud_probability: float = Field(..., ge=0, le=1)
    risk_score: float = Field(..., ge=0, le=100)
    risk_band: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    decision: Literal["BLOCK", "REVIEW", "ALLOW"]
    threshold: float
    anomaly_score: float
    reasons: List[str]
    top_features: List[TopFeature]
    model_version: str
    latency_ms: float


class BatchScoreRequest(BaseModel):
    transactions: List[TransactionRequest]


class BatchScoreResponse(BaseModel):
    results: List[ScoreResponse]
    summary: dict


class HealthResponse(BaseModel):
    status: Literal["ok", "loading", "error"]
    model_version: str
    metrics: dict
    feature_count: int
