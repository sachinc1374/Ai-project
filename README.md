# 🛡️ God-Level Fraud Detection System

A production-grade, end-to-end fraud detection platform for **Banking, Finance, and Insurance** sectors — built with stacked ensemble ML, SHAP explainability, real-time FastAPI scoring, and a Streamlit ops dashboard.

> Single model learns cross-domain fraud signals across 14+ fraud typologies (account takeover, card-not-present, money mule, UPI scams, synthetic identity loans, wash trading, premature insurance claims, provider-doctor nexus, staged accidents, and more).

---

## 🎯 What Makes This "God-Level"

| Capability | Implementation |
|---|---|
| **Multi-domain** | One unified model for Banking + Finance + Insurance |
| **Stacked ensemble** | XGBoost + LightGBM + RandomForest → calibrated LR meta-learner + IsolationForest tie-breaker |
| **Class imbalance** | SMOTE on training folds only (no leakage) + cost-sensitive threshold tuning |
| **Cost-sensitive** | Optimises business-cost (FN ₹5000, FP ₹50, TP ₹25) — not just F1 |
| **Calibrated** | Isotonic-calibrated probabilities — directly usable for risk-based pricing |
| **Explainable** | TreeSHAP per prediction with human-readable reasons (e.g., "new device + late-night + foreign IP") |
| **14+ fraud typologies** | ATO, CNP, MULE, UPI_SCAM, ATM_SKIM, SYN_ID_LOAN, INCOME_LIE, PUMP_DUMP, WASH_TRADE, PREMATURE, INFLATED, NEXUS, STAGED, DUPLICATE |
| **Real-time API** | FastAPI with `/score`, `/score/batch`, `/explain`, `/global-importance` |
| **Ops dashboard** | Streamlit with live scoring + monitoring + PSI drift detection |
| **Comprehensive eval** | ROC-AUC, PR-AUC, KS, Brier, lift@k, per-typology recall, per-domain breakdown |
| **Docker-ready** | Multi-stage Dockerfile + docker-compose for train/api/dashboard |

---

## 📊 Architecture

```
                   ┌─────────────────────────────────────────────┐
                   │      Synthetic Data Generator               │
                   │  Banking · Finance · Insurance              │
                   │  14+ realistic fraud typologies             │
                   └────────────────┬────────────────────────────┘
                                    │
                                    ▼
                   ┌─────────────────────────────────────────────┐
                   │      FraudFeatureEngineer                   │
                   │  • per-customer baselines                   │
                   │  • velocity windows (1H/24H/7D)             │
                   │  • target encoding (smoothed)               │
                   │  • domain risk scores                       │
                   │  • behavioral deviations                    │
                   └────────────────┬────────────────────────────┘
                                    │
                                    ▼
            ┌───────────────────────┴───────────────────────┐
            │              FraudEnsemble                    │
            │                                               │
            │   XGBoost   LightGBM   RandomForest           │
            │      └─────────┴─────────┘                    │
            │                │                              │
            │     Calibrated LogisticRegression  (meta)     │
            │                │                              │
            │       IsolationForest (anomaly tie-break)     │
            │                │                              │
            │       Cost-sensitive threshold tuning         │
            └───────────────────────┬───────────────────────┘
                                    │
                ┌───────────────────┼───────────────────┐
                ▼                   ▼                   ▼
          FastAPI            Streamlit            FraudExplainer
          (real-time)        (dashboard)         (SHAP reasons)
```

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Train the model (medium dataset ~115k rows, ~3-5 min on CPU)
python -m scripts.train

# 3. Smoke test - score 4 demo transactions
python -m scripts.score_demo

# 4. Launch the API
uvicorn api.main:app --host 0.0.0.0 --port 8000
# → http://localhost:8000/docs

# 5. Launch the dashboard (in a separate terminal)
streamlit run dashboard/app.py
# → http://localhost:8501
```

Or with Docker:

```bash
docker compose up --build
# train → api on :8000 → dashboard on :8501
```

Or via Makefile:

```bash
make install        # pip install
make train-quick    # 30-second smoke test
make train          # full training (~3-5 min)
make demo           # score 4 demo transactions
make api            # uvicorn on :8000
make dashboard      # streamlit on :8501
make test           # pytest
```

---

## 📡 API Usage

### Single transaction

```bash
curl -X POST http://localhost:8000/score \
  -H "Content-Type: application/json" \
  -d '{
    "txn_id": "TXN_001",
    "customer_id": "CUST_42",
    "domain": "BANKING",
    "amount": 180000,
    "txn_type": "CARD_CNP",
    "merchant_category": "ELECTRONICS",
    "city": "Lagos",
    "home_city": "Mumbai",
    "is_foreign": true,
    "is_new_device": true,
    "card_present": false,
    "auth_method": "OTP",
    "ip_country": "NG",
    "hour": 2
  }'
```

Response:

```json
{
  "txn_id": "TXN_001",
  "fraud_probability": 0.9472,
  "risk_score": 84.7,
  "risk_band": "CRITICAL",
  "decision": "BLOCK",
  "threshold": 0.31,
  "anomaly_score": 0.78,
  "reasons": [
    "foreign transaction (value: True)",
    "new/unrecognised device (value: True)",
    "late-night transaction (value: 1)"
  ],
  "top_features": [...],
  "model_version": "1.0.0",
  "latency_ms": 42.1
}
```

### Other endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/healthz` | Liveness + headline metrics |
| POST | `/score` | Single transaction (with SHAP) |
| POST | `/score/batch` | Up to 1000 transactions |
| POST | `/explain` | Top-10 SHAP features for one txn |
| GET | `/global-importance` | Cached top-25 global features |
| GET | `/docs` | Swagger UI |

---

## 🔬 Model Details

### Fraud typologies modelled

**Banking**
- `ATO` — Account takeover (new device + geo change + velocity burst)
- `CNP` — Card-not-present (foreign merchant, midnight, high ticket)
- `MULE` — Money mule (many small inflows → one large outflow)
- `UPI_SCAM` — UPI fraud (new beneficiary + unusual hour + round amount)
- `ATM_SKIM` — ATM skimming (multiple withdrawals, magstripe, short window)

**Finance**
- `SYN_ID_LOAN` — Synthetic identity loan (thin file + perfect credit + high ask)
- `INCOME_LIE` — Income mis-statement (stated vs bureau gap)
- `PUMP_DUMP` — Pump-and-dump trades (small-cap + sudden volume + off-hours)
- `WASH_TRADE` — Self-matching trades

**Insurance**
- `PREMATURE` — Claim very close to policy start
- `INFLATED` — Claim amount near sum-insured cap
- `NEXUS` — Provider-patient nexus (repeat hospital + repeat doctor)
- `STAGED` — Staged accident (low-impact vehicle, high body injury)
- `DUPLICATE` — Same incident, multiple insurers

### Feature engineering highlights

- **Velocity features** — rolling counts/sums per customer over 1H, 24H, 7D
- **Behavioural deviation** — z-score of amount vs customer's legit baseline
- **Target encoding** — Bayesian-smoothed for city / home_city
- **Geo mismatch** — `|te_city - te_home_city|`
- **Device fingerprint** — known/unknown device for the customer
- **Domain risk scores** — auth_strength, income_mismatch, LTI, claim/SI ratio, premature flag

### Cost-sensitive optimisation

The decision threshold is selected to minimise expected business cost:

```
cost = TP·₹25 + FP·₹50 + FN·₹5000 + TN·₹0
```

so blocking 100 legit txns is acceptable to catch one ₹50k fraud.

---

## 📈 Expected Performance

On the synthetic dataset (medium preset, 80% / 20% train/test split):

| Metric | Typical value |
|---|---|
| ROC-AUC | 0.985+ |
| PR-AUC  | 0.85+ |
| KS      | 0.90+ |
| Recall @ tuned threshold | 90%+ |
| Precision @ tuned threshold | 70%+ |
| Top-1% lift over random | 60-80× |

The model also reports per-typology recall and per-domain breakdown, so you can see whether specific attack patterns are slipping through.

---

## 🗂️ Project Structure

```
.
├── api/                          # FastAPI service
│   ├── main.py                   #   endpoints, lifespan, model loading
│   └── schemas.py                #   pydantic v2 schemas
├── dashboard/
│   └── app.py                    # Streamlit dashboard (5 pages)
├── scripts/
│   ├── train.py                  # end-to-end training script
│   └── score_demo.py             # CLI demo - 4 sample transactions
├── src/
│   ├── data/                     # synthetic data generators
│   │   └── generator.py
│   ├── features/                 # feature engineering
│   │   └── engineering.py
│   ├── models/                   # stacked ensemble
│   │   └── ensemble.py
│   ├── evaluation/               # metrics + plots + reports
│   │   └── metrics.py
│   └── explainability/           # SHAP wrapper
│       └── shap_explain.py
├── tests/                        # pytest unit + smoke tests
├── artifacts/                    # generated models, plots, reports
├── data/                         # generated datasets
├── requirements.txt
├── Dockerfile                    # multi-stage: api / dashboard / train
├── docker-compose.yml
├── Makefile
└── README.md
```

---

## 🧪 Testing

```bash
make test
# pytest tests/ -q
```

Three test files:
- `test_data.py` — generator shape + schema invariants
- `test_features.py` — engineer fit/transform consistency, no NaN/Inf
- `test_pipeline.py` — end-to-end smoke test (train → score → evaluate)

---

## 🔧 Configuration

Environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `FRAUD_ARTIFACT_DIR` | `artifacts/models` | Where API/dashboard load model from |
| `FRAUD_MODEL_VERSION` | `1.0.0` | Reported in `/healthz` |

Cost matrix (in `scripts/train.py`):

```python
CostMatrix(
    fn_cost=5_000.0,    # cost of letting fraud through (chargeback + reputation)
    fp_cost=50.0,       # friction cost of blocking a legit txn
    tp_cost=25.0,       # analyst review cost
    tn_cost=0.0,
)
```

Tune these for your business and the threshold will retune automatically.

---

## 📝 Productionisation Notes

What this repo gives you out-of-the-box:
- ✅ Reproducible synthetic dataset
- ✅ Feature engineering with stateful fit/transform
- ✅ Multi-base stacked ensemble with calibration
- ✅ SHAP explainability with human-readable reasons
- ✅ FastAPI service with batch + single + explain
- ✅ Streamlit dashboard with PSI drift monitoring
- ✅ Docker + docker-compose
- ✅ Tests

What you'd add for real production:
- 🔌 Replace synthetic data with your warehouse (BigQuery / Snowflake)
- 🔌 Feature store integration (Feast / Tecton) for low-latency velocity features
- 🔌 Model registry (MLflow) for versioning + A/B testing
- 🔌 Online learning / shadow scoring + champion-challenger
- 🔌 KMS-backed secrets for any external lookups
- 🔌 Authn/z on the API (JWT or mTLS)
- 🔌 Redis cache in front of `/score` for repeat-customer features

---

## 🛡️ Disclaimer

The synthetic data and fraud rates are illustrative. Real-world fraud rates vary widely:
- Banking cards: 0.5–2 bps of volume
- Insurance claims: 5–10% by count (varies by line)
- Lending: 1–5% by application

Always train on your own labelled data before deploying.

---

## 📜 License

MIT — use it, ship it, profit.
