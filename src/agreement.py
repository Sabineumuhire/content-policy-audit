"""Step 1: How consistently do raters apply each policy category?

Low agreement on a category means its definition leaves room for interpretation,
which makes it hard to enforce consistently. Outputs:
  outputs/tables/agreement_by_category.csv
  outputs/tables/split_decisions_by_category.csv
  outputs/tables/rater_calibration_summary.csv
  outputs/figures/agreement_by_category.png
  outputs/figures/rater_agreement_distribution.png
"""
import duckdb
import numpy as np
import pandas as pd

from config import COMMENT_ATTRS, FIG, PROCESSED, SEED, SQL, TAB
from plotstyle import BLUE, INK_2, ORANGE, plt, style

LABELS = {"toxic": "Toxic (overall)", "severe_toxic": "Severely toxic",
          "obscene": "Obscene", "threat": "Threat", "insult": "Insult",
          "identity_attack": "Identity attack", "sexual_explicit": "Sexually explicit"}


def kripp_alpha_binary(m: np.ndarray, k: np.ndarray) -> float:
    """Krippendorff's alpha for a yes/no label, from per-item rater counts.

    m = raters per item, k = raters who said "yes". Items with < 2 raters are dropped.
    alpha = 1 - observed disagreement / disagreement expected by chance.
    """
    keep = m >= 2
    m, k = m[keep].astype(float), k[keep].astype(float)
    n = m.sum()                                  # pairable judgments
    n_yes, n_no = k.sum(), (m - k).sum()
    observed = 2 * np.sum(k * (m - k) / (m - 1)) / n
    expected = 2 * n_yes * n_no / (n * (n - 1))
    return np.nan if expected == 0 else 1 - observed / expected


def bootstrap_ci(m, k, reps=300, seed=SEED):
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(m), size=(reps, len(m)))
    stats = [kripp_alpha_binary(m[i], k[i]) for i in idx]
    return np.nanpercentile(stats, [2.5, 97.5])


def main():
    style()
    con = duckdb.connect()
    con.execute(f"CREATE VIEW annotations AS SELECT * FROM '{PROCESSED / 'annotations.parquet'}'")
    counts = con.execute((SQL / "02_item_counts.sql").read_text()).df()

    # --- 1. Agreement per policy category -------------------------------------------
    rows = []
    for cat, g in counts.groupby("category"):
        m, k = g["n_raters"].to_numpy(), g["n_flagged"].to_numpy()
        lo, hi = bootstrap_ci(m, k)
        rows.append({"category": cat, "label": LABELS.get(cat, cat),
                     "alpha": kripp_alpha_binary(m, k), "ci_low": lo, "ci_high": hi,
                     "comments": len(g), "flag_rate": k.sum() / m.sum()})
    agree = pd.DataFrame(rows).sort_values("alpha")
    agree.to_csv(TAB / "agreement_by_category.csv", index=False)
    print(agree.round(3).to_string(index=False))

    fig, ax = plt.subplots(figsize=(7, 3.6))
    y = np.arange(len(agree))
    ax.barh(y, agree["alpha"], color=BLUE, height=0.55)
    ax.errorbar(agree["alpha"], y, xerr=[agree["alpha"] - agree["ci_low"],
                agree["ci_high"] - agree["alpha"]], fmt="none", ecolor=INK_2, lw=1)
    ax.set_yticks(y, agree["label"])
    ax.axvline(0.667, color=INK_2, ls="--", lw=1)
    ax.text(0.672, len(agree) - 0.6, "0.667: lowest level usually\naccepted for tentative conclusions",
            fontsize=8, color=INK_2, va="top")
    ax.set_xlim(0, 1)
    ax.set_xlabel("Krippendorff's alpha (1 = perfect agreement, 0 = chance)")
    ax.set_title("How consistently raters apply each policy category")
    fig.savefig(FIG / "agreement_by_category.png")
    plt.close(fig)

    # --- 2. Split decisions: comments where raters were divided ------------------
    con.execute(f"CREATE VIEW comments AS SELECT * FROM '{PROCESSED / 'comments.parquet'}'")
    split = con.execute(" UNION ALL ".join(
        f"SELECT '{c}' AS category, avg(CASE WHEN {c} BETWEEN 0.3 AND 0.7 THEN 1.0 ELSE 0 END) "
        f"AS share_split, avg(CASE WHEN {c} >= 0.5 THEN 1.0 ELSE 0 END) AS share_flagged "
        f"FROM comments" for c in COMMENT_ATTRS)).df()
    split.to_csv(TAB / "split_decisions_by_category.csv", index=False)

    # --- 3. Rater calibration: who drifts from their peers? -----------------------
    raters = con.execute((SQL / "03_rater_calibration.sql").read_text()).df()
    active = raters[raters["n_decisions"] >= 50].dropna(subset=["agreement_with_peers"])
    summary = pd.DataFrame([{
        "raters_with_50plus_decisions": len(active),
        "median_agreement_with_peers": active["agreement_with_peers"].median(),
        "share_below_70pct_agreement": (active["agreement_with_peers"] < 0.70).mean(),
        "median_flag_rate": active["flag_rate"].median(),
        "p10_flag_rate": active["flag_rate"].quantile(0.10),
        "p90_flag_rate": active["flag_rate"].quantile(0.90),
    }])
    summary.to_csv(TAB / "rater_calibration_summary.csv", index=False)
    print(summary.round(3).T.to_string(header=False))

    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.hist(active["agreement_with_peers"], bins=40, color=BLUE, edgecolor="white", linewidth=0.5)
    ax.axvline(0.70, color=ORANGE, lw=2)
    ax.text(0.695, ax.get_ylim()[1] * 0.95, "Below 70%: candidates\nfor recalibration",
            ha="right", va="top", fontsize=8, color=INK_2)
    ax.set_xlabel("Share of a rater's decisions that match the other raters' majority")
    ax.set_ylabel("Raters")
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    ax.set_title("How often each rater agrees with their peers (50+ decisions)")
    fig.savefig(FIG / "rater_agreement_distribution.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
