import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "processed" / "cookie_cats_clean.csv"
FIG_DIR = ROOT / "reports" / "figures"
METRICS_PATH = ROOT / "reports" / "metrics.json"

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams["figure.dpi"] = 130
plt.rcParams["savefig.bbox"] = "tight"

SEED = 42
np.random.seed(SEED)
ALPHA = 0.05
N_BOOTSTRAP = 10000


def srm_check(df, insights):
    counts = df["version"].value_counts()
    n_control, n_treatment = counts["gate_30"], counts["gate_40"]
    chi2, p = stats.chisquare([n_control, n_treatment])
    insights["srm"] = {
        "n_gate_30": int(n_control), "n_gate_40": int(n_treatment),
        "expected_ratio": 0.5, "actual_ratio_gate_40": round(n_treatment / (n_control + n_treatment), 4),
        "chi2": round(float(chi2), 4), "p_value": round(float(p), 4),
        "srm_detected": bool(p < 0.01),
    }
    print("SRM check:", insights["srm"])


def two_proportion_ztest(df, col, insights, key):
    a = df[df["version"] == "gate_30"][col]
    b = df[df["version"] == "gate_40"][col]
    n1, n2 = len(a), len(b)
    p1, p2 = a.mean(), b.mean()
    p_pool = (a.sum() + b.sum()) / (n1 + n2)
    se = np.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se
    p_value = 2 * (1 - stats.norm.cdf(abs(z)))
    insights[key] = {
        "gate_30_rate": round(float(p1), 4), "gate_40_rate": round(float(p2), 4),
        "abs_diff_pp": round(float((p1 - p2) * 100), 3),
        "rel_diff_pct": round(float((p2 - p1) / p1 * 100), 2),
        "z_stat": round(float(z), 4), "p_value": round(float(p_value), 5),
        "significant_at_0.05": bool(p_value < ALPHA),
    }
    print(key, insights[key])
    return p1, p2, a, b


def bootstrap_ci(a, b, insights, key, n_boot=N_BOOTSTRAP):
    diffs = np.empty(n_boot)
    a_vals, b_vals = a.values, b.values
    for i in range(n_boot):
        sample_a = np.random.choice(a_vals, size=len(a_vals), replace=True)
        sample_b = np.random.choice(b_vals, size=len(b_vals), replace=True)
        diffs[i] = sample_b.mean() - sample_a.mean()
    ci_low, ci_high = np.percentile(diffs, [2.5, 97.5])
    insights[key] = {
        "bootstrap_mean_diff_pp": round(float(diffs.mean() * 100), 3),
        "ci_95_low_pp": round(float(ci_low * 100), 3),
        "ci_95_high_pp": round(float(ci_high * 100), 3),
        "ci_excludes_zero": bool(ci_low > 0 or ci_high < 0),
    }
    print(key, insights[key])
    return diffs


def peeking_simulation(df, insights):
    df_shuffled = df.sample(frac=1, random_state=SEED).reset_index(drop=True)
    checkpoints = np.linspace(500, len(df_shuffled), 40).astype(int)
    would_have_stopped = None
    trace = []
    for n in checkpoints:
        sub = df_shuffled.iloc[:n]
        a = sub[sub["version"] == "gate_30"]["retention_1"]
        b = sub[sub["version"] == "gate_40"]["retention_1"]
        if len(a) < 30 or len(b) < 30:
            continue
        n1, n2 = len(a), len(b)
        p1, p2 = a.mean(), b.mean()
        p_pool = (a.sum() + b.sum()) / (n1 + n2)
        se = np.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2)) if p_pool not in (0, 1) else np.nan
        z = (p1 - p2) / se if se and not np.isnan(se) else 0
        p_value = 2 * (1 - stats.norm.cdf(abs(z))) if se else 1.0
        trace.append({"n": int(n), "p_value": float(p_value)})
        if p_value < ALPHA and would_have_stopped is None:
            would_have_stopped = int(n)

    insights["peeking_simulation"] = {
        "final_n": len(df_shuffled),
        "would_have_stopped_early_at_n": would_have_stopped,
        "final_p_value_retention_1": trace[-1]["p_value"] if trace else None,
        "note": "Simulates checking significance repeatedly as data accumulates, on retention_1 only",
    }
    print("Peeking simulation:", insights["peeking_simulation"])
    return trace


def main():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(DATA_PATH)
    insights = {}

    srm_check(df, insights)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    clipped = df["sum_gamerounds"].clip(upper=df["sum_gamerounds"].quantile(0.99))
    axes[0].hist(clipped, bins=60, color="#1B6B6B")
    axes[0].set_title("sum_gamerounds distribution (clipped at 99th pct)")
    axes[0].set_xlabel("Game rounds in first 14 days")

    without_outlier = df[~df["is_extreme_outlier"]]["sum_gamerounds"]
    axes[1].boxplot([df["sum_gamerounds"], without_outlier], tick_labels=["With outlier", "Without outlier"])
    axes[1].set_title(f"The famous outlier: 1 player, {int(df['sum_gamerounds'].max()):,} rounds")
    axes[1].set_ylabel("Game rounds")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "01_gamerounds_distribution.png")
    plt.close(fig)

    insights["outlier_impact"] = {
        "mean_with_outlier": round(float(df["sum_gamerounds"].mean()), 2),
        "mean_without_outlier": round(float(without_outlier.mean()), 2),
        "median_with_outlier": float(df["sum_gamerounds"].median()),
    }

    p1_r1, p2_r1, a_r1, b_r1 = two_proportion_ztest(df, "retention_1", insights, "retention_1_test")
    p1_r7, p2_r7, a_r7, b_r7 = two_proportion_ztest(df, "retention_7", insights, "retention_7_test")

    diffs_r1 = bootstrap_ci(a_r1, b_r1, insights, "retention_1_bootstrap")
    diffs_r7 = bootstrap_ci(a_r7, b_r7, insights, "retention_7_bootstrap")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, diffs, name, p1, p2 in [
        (axes[0], diffs_r1, "1-day retention", p1_r1, p2_r1),
        (axes[1], diffs_r7, "7-day retention", p1_r7, p2_r7),
    ]:
        ax.hist(diffs * 100, bins=60, color="#2C5F8A")
        ax.axvline(0, color="#B0402E", ls="--", label="No difference")
        ax.set_title(f"{name}: bootstrap dist. of (gate_40 - gate_30)")
        ax.set_xlabel("Difference in retention rate (pp)")
        ax.legend()
    plt.tight_layout()
    fig.savefig(FIG_DIR / "02_bootstrap_distributions.png")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for ax, col, title in [(axes[0], "retention_1", "1-day retention"), (axes[1], "retention_7", "7-day retention")]:
        rates = df.groupby("version")[col].mean() * 100
        colors = ["#1B6B6B", "#A15A2A"]
        ax.bar(rates.index, rates.values, color=colors)
        ax.set_title(title)
        ax.set_ylabel("Retention rate (%)")
        for i, v in enumerate(rates.values):
            ax.text(i, v + 0.3, f"{v:.2f}%", ha="center")
    plt.tight_layout()
    fig.savefig(FIG_DIR / "03_retention_by_group.png")
    plt.close(fig)

    bins = [0, 10, 50, 200, df["sum_gamerounds"].max() + 1]
    labels = ["0-10 (light)", "11-50 (casual)", "51-200 (regular)", "200+ (heavy)"]
    df["engagement_segment"] = pd.cut(df["sum_gamerounds"], bins=bins, labels=labels, include_lowest=True)
    segment_table = df.groupby(["engagement_segment", "version"], observed=True)["retention_7"].mean().unstack() * 100
    insights["segment_analysis_retention_7_pct"] = segment_table.round(2).to_dict()

    fig, ax = plt.subplots(figsize=(9, 5))
    segment_table.plot(kind="bar", ax=ax, color=["#1B6B6B", "#A15A2A"])
    ax.set_ylabel("7-day retention rate (%)")
    ax.set_title("7-day retention by engagement segment and group")
    ax.set_xticklabels(ax.get_xticklabels(), rotation=15)
    plt.tight_layout()
    fig.savefig(FIG_DIR / "04_segment_analysis.png")
    plt.close(fig)

    trace = peeking_simulation(df, insights)
    fig, ax = plt.subplots(figsize=(9, 5))
    ns = [t["n"] for t in trace]
    ps = [t["p_value"] for t in trace]
    ax.plot(ns, ps, color="#1B6B6B", lw=2, marker="o", ms=3)
    ax.axhline(ALPHA, color="#B0402E", ls="--", label=f"alpha = {ALPHA}")
    ax.set_xlabel("Cumulative sample size")
    ax.set_ylabel("p-value (retention_1 test)")
    ax.set_title("The peeking problem: p-value as data accumulates")
    ax.legend()
    fig.savefig(FIG_DIR / "05_peeking_simulation.png")
    plt.close(fig)

    METRICS_PATH.write_text(json.dumps(insights, indent=2, default=str), encoding="utf-8")
    print(f"\nSaved metrics -> {METRICS_PATH}")


if __name__ == "__main__":
    main()
