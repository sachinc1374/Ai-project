"""
Comprehensive evaluation for the fraud ensemble.

What we report (and why)
------------------------
* ROC-AUC                 -> rank-quality, threshold-free
* PR-AUC (avg precision)  -> the right metric under heavy class imbalance
* KS statistic            -> credit-risk industry standard separation metric
* Brier score             -> calibration of probabilities
* Confusion matrix        -> raw counts at the deployed threshold
* Precision / Recall / F1 -> classical
* Cost @ threshold        -> expected business loss under cost matrix
* Lift @ k%               -> "if we review top-k%, how much fraud do we catch?"
* Per-typology recall     -> shows whether we miss specific attack patterns
* Per-domain breakdown    -> Banking vs Finance vs Insurance performance

Plots written to disk:
  - roc_curve.png
  - pr_curve.png
  - confusion_matrix.png
  - calibration_curve.png
  - score_distribution.png
  - per_typology_recall.png
  - cost_vs_threshold.png
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import (
    auc,
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    precision_recall_curve,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    roc_curve,
)


# --------------------------------------------------------------------------- #
# Plot helpers
# --------------------------------------------------------------------------- #

def _maybe_plt():
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        return plt
    except Exception:  # noqa: BLE001
        return None


# --------------------------------------------------------------------------- #
# Evaluator
# --------------------------------------------------------------------------- #

@dataclass
class FraudEvaluator:
    """Holds the model + cost matrix and produces a complete report."""

    model: Any                          # FraudEnsemble or anything with predict_proba
    cost_matrix: Any                    # CostMatrix instance
    output_dir: Path = Path("artifacts")

    def __post_init__(self) -> None:
        self.output_dir = Path(self.output_dir)
        (self.output_dir / "plots").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "reports").mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    # Core
    # ------------------------------------------------------------------ #

    def evaluate(
        self,
        X: pd.DataFrame,
        y: np.ndarray,
        meta_df: Optional[pd.DataFrame] = None,
        threshold: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Return a dict report. Plots are persisted as side-effect."""
        y = np.asarray(y).astype(int)
        proba = self.model.predict_proba(X)[:, 1]
        thr = threshold if threshold is not None else float(getattr(
            self.model, "threshold_", 0.5))
        pred = (proba >= thr).astype(int)

        # ---- headline metrics --------------------------------------- #
        report: Dict[str, Any] = {
            "threshold": thr,
            "n_samples": int(len(y)),
            "fraud_rate": float(y.mean()),
            "roc_auc": float(roc_auc_score(y, proba)),
            "pr_auc": float(average_precision_score(y, proba)),
            "brier_score": float(brier_score_loss(y, proba)),
            "ks_statistic": float(self._ks_stat(y, proba)),
            "precision": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)),
            "f1": float(f1_score(y, pred, zero_division=0)),
        }

        # ---- confusion matrix --------------------------------------- #
        cm = confusion_matrix(y, pred)
        tn, fp, fn, tp = cm.ravel()
        report["confusion_matrix"] = {
            "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
        }

        # ---- cost-sensitive metric ---------------------------------- #
        c = self.cost_matrix
        cost = (tp * c.tp_cost + fp * c.fp_cost
                + fn * c.fn_cost + tn * c.tn_cost)
        # baseline = block nothing
        baseline_cost = int(y.sum()) * c.fn_cost
        report["business_cost"] = {
            "total_inr": float(cost),
            "baseline_block_nothing": float(baseline_cost),
            "savings_inr": float(baseline_cost - cost),
            "savings_pct": float((baseline_cost - cost) /
                                  max(baseline_cost, 1.0) * 100.0),
        }

        # ---- lift @ k --------------------------------------------- #
        report["lift"] = self._lift_at_k(y, proba, ks=(0.01, 0.05, 0.10, 0.20))

        # ---- per-typology and per-domain --------------------------- #
        if meta_df is not None:
            if "fraud_typology" in meta_df.columns:
                report["recall_by_typology"] = self._recall_by_group(
                    y, pred, meta_df["fraud_typology"].values)
            if "domain" in meta_df.columns:
                report["metrics_by_domain"] = self._metrics_by_domain(
                    y, proba, pred, meta_df["domain"].values)

        # ---- save report ------------------------------------------- #
        report_path = self.output_dir / "reports" / "evaluation_report.json"
        report_path.write_text(json.dumps(report, indent=2, default=str))

        # ---- plots ------------------------------------------------- #
        self._make_plots(y, proba, pred, meta_df, thr)
        return report

    # ------------------------------------------------------------------ #
    # Metric helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _ks_stat(y: np.ndarray, p: np.ndarray) -> float:
        order = np.argsort(p)
        y_sorted = y[order]
        cum_pos = np.cumsum(y_sorted) / max(y_sorted.sum(), 1)
        cum_neg = np.cumsum(1 - y_sorted) / max((1 - y_sorted).sum(), 1)
        return float(np.max(np.abs(cum_pos - cum_neg)))

    @staticmethod
    def _lift_at_k(y: np.ndarray, p: np.ndarray,
                   ks: tuple = (0.01, 0.05, 0.1, 0.2)) -> Dict[str, Dict[str, float]]:
        out: Dict[str, Dict[str, float]] = {}
        order = np.argsort(-p)            # descending probability
        y_sorted = y[order]
        total_fraud = max(int(y.sum()), 1)
        for k in ks:
            cutoff = max(1, int(np.ceil(k * len(y))))
            top = y_sorted[:cutoff]
            captured = int(top.sum())
            recall = captured / total_fraud
            base_rate = float(y.mean())
            precision = captured / cutoff
            lift = (precision / base_rate) if base_rate > 0 else float("nan")
            out[f"top_{int(k * 100)}pct"] = {
                "reviewed": int(cutoff),
                "fraud_caught": int(captured),
                "recall": float(recall),
                "precision": float(precision),
                "lift_over_random": float(lift),
            }
        return out

    @staticmethod
    def _recall_by_group(y: np.ndarray, pred: np.ndarray,
                         group: np.ndarray) -> Dict[str, Dict[str, float]]:
        out: Dict[str, Dict[str, float]] = {}
        for g in np.unique(group):
            if g in (None, "", "NONE"):
                continue
            mask = group == g
            n = int(mask.sum())
            if n == 0:
                continue
            tp = int(((pred == 1) & (y == 1) & mask).sum())
            fn = int(((pred == 0) & (y == 1) & mask).sum())
            recall = tp / max(tp + fn, 1)
            out[str(g)] = {"n": n, "tp": tp, "fn": fn, "recall": float(recall)}
        return out

    def _metrics_by_domain(self, y: np.ndarray, p: np.ndarray,
                           pred: np.ndarray, dom: np.ndarray) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for d in np.unique(dom):
            mask = dom == d
            if mask.sum() == 0 or len(np.unique(y[mask])) < 2:
                continue
            out[str(d)] = {
                "n": int(mask.sum()),
                "fraud_rate": float(y[mask].mean()),
                "roc_auc": float(roc_auc_score(y[mask], p[mask])),
                "pr_auc": float(average_precision_score(y[mask], p[mask])),
                "precision": float(precision_score(y[mask], pred[mask],
                                                    zero_division=0)),
                "recall": float(recall_score(y[mask], pred[mask],
                                              zero_division=0)),
            }
        return out

    # ------------------------------------------------------------------ #
    # Plots
    # ------------------------------------------------------------------ #

    def _make_plots(self, y: np.ndarray, proba: np.ndarray,
                    pred: np.ndarray, meta_df: Optional[pd.DataFrame],
                    thr: float) -> None:
        plt = _maybe_plt()
        if plt is None:
            print("[evaluator] matplotlib not installed - skipping plots")
            return

        plot_dir = self.output_dir / "plots"

        # 1) ROC
        fpr, tpr, _ = roc_curve(y, proba)
        plt.figure(figsize=(6, 5))
        plt.plot(fpr, tpr, lw=2, label=f"AUC = {auc(fpr, tpr):.4f}")
        plt.plot([0, 1], [0, 1], "k--", alpha=0.5)
        plt.xlabel("False Positive Rate")
        plt.ylabel("True Positive Rate")
        plt.title("ROC Curve")
        plt.legend()
        plt.tight_layout()
        plt.savefig(plot_dir / "roc_curve.png", dpi=120)
        plt.close()

        # 2) PR
        prec, rec, _ = precision_recall_curve(y, proba)
        ap = average_precision_score(y, proba)
        plt.figure(figsize=(6, 5))
        plt.plot(rec, prec, lw=2, label=f"AP = {ap:.4f}")
        plt.xlabel("Recall")
        plt.ylabel("Precision")
        plt.title("Precision-Recall Curve")
        plt.legend()
        plt.tight_layout()
        plt.savefig(plot_dir / "pr_curve.png", dpi=120)
        plt.close()

        # 3) Confusion matrix
        cm = confusion_matrix(y, pred)
        plt.figure(figsize=(5, 4))
        plt.imshow(cm, cmap="Blues")
        plt.xticks([0, 1], ["Legit", "Fraud"])
        plt.yticks([0, 1], ["Legit", "Fraud"])
        for (i, j), v in np.ndenumerate(cm):
            plt.text(j, i, f"{v}", ha="center", va="center",
                     color="white" if v > cm.max() / 2 else "black")
        plt.xlabel("Predicted")
        plt.ylabel("Actual")
        plt.title(f"Confusion Matrix @ threshold={thr:.3f}")
        plt.colorbar()
        plt.tight_layout()
        plt.savefig(plot_dir / "confusion_matrix.png", dpi=120)
        plt.close()

        # 4) Calibration curve
        bins = np.linspace(0, 1, 11)
        idx = np.digitize(proba, bins) - 1
        pred_bins, true_bins = [], []
        for b in range(len(bins) - 1):
            mask = idx == b
            if mask.sum() > 0:
                pred_bins.append(proba[mask].mean())
                true_bins.append(y[mask].mean())
        plt.figure(figsize=(5, 5))
        plt.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Perfect")
        plt.plot(pred_bins, true_bins, "o-", label="Model")
        plt.xlabel("Mean predicted probability")
        plt.ylabel("Observed fraud rate")
        plt.title("Calibration Curve")
        plt.legend()
        plt.tight_layout()
        plt.savefig(plot_dir / "calibration_curve.png", dpi=120)
        plt.close()

        # 5) Score distribution (legit vs fraud)
        plt.figure(figsize=(7, 4))
        plt.hist(proba[y == 0], bins=50, alpha=0.6, label="Legit", color="#3b82f6")
        plt.hist(proba[y == 1], bins=50, alpha=0.6, label="Fraud", color="#ef4444")
        plt.axvline(thr, color="black", lw=2, ls="--",
                     label=f"threshold={thr:.3f}")
        plt.xlabel("Predicted fraud probability")
        plt.ylabel("Count")
        plt.title("Score Distribution by Class")
        plt.yscale("log")
        plt.legend()
        plt.tight_layout()
        plt.savefig(plot_dir / "score_distribution.png", dpi=120)
        plt.close()

        # 6) Per-typology recall
        if meta_df is not None and "fraud_typology" in meta_df.columns:
            recalls = self._recall_by_group(y, pred,
                                              meta_df["fraud_typology"].values)
            if recalls:
                names = list(recalls.keys())
                vals = [recalls[k]["recall"] for k in names]
                plt.figure(figsize=(8, max(3, 0.35 * len(names))))
                bars = plt.barh(names, vals, color="#10b981")
                for b, v in zip(bars, vals):
                    plt.text(min(v + 0.02, 1.0), b.get_y() + b.get_height() / 2,
                             f"{v:.2%}", va="center")
                plt.xlim(0, 1.1)
                plt.xlabel("Recall (fraction caught)")
                plt.title("Per-Typology Recall")
                plt.tight_layout()
                plt.savefig(plot_dir / "per_typology_recall.png", dpi=120)
                plt.close()

        # 7) Cost vs threshold sweep
        c = self.cost_matrix
        ts = np.linspace(0.01, 0.99, 99)
        costs = []
        for t in ts:
            p = (proba >= t).astype(int)
            tp = int(((p == 1) & (y == 1)).sum())
            fp = int(((p == 1) & (y == 0)).sum())
            fn = int(((p == 0) & (y == 1)).sum())
            tn = int(((p == 0) & (y == 0)).sum())
            costs.append(tp * c.tp_cost + fp * c.fp_cost
                          + fn * c.fn_cost + tn * c.tn_cost)
        plt.figure(figsize=(7, 4))
        plt.plot(ts, costs, lw=2)
        plt.axvline(thr, color="red", ls="--", label=f"chosen = {thr:.3f}")
        plt.xlabel("Decision threshold")
        plt.ylabel("Expected business cost (INR)")
        plt.title("Cost vs Threshold")
        plt.legend()
        plt.tight_layout()
        plt.savefig(plot_dir / "cost_vs_threshold.png", dpi=120)
        plt.close()
