"""Step 2: Is the policy applied consistently to comments that mention identity groups?

Two views, both compared with comments that mention no identity group:
  A. Comment level (all ~425k identity-labeled comments): how often the identity-attack
     rule is invoked by at least one rater vs. by a majority of raters.
  B. Rater level (the sampled comments with individual decisions): Krippendorff's alpha
     for the overall toxic label within each group.

Why not simply compare flag rates for "benign" identity mentions? Because "benign" would
have to be defined by the same raters' votes, which biases the comparison. Disagreement
needs no such definition.

Outputs:
  outputs/tables/identity_enforcement.csv
  outputs/tables/agreement_by_identity.csv
  outputs/figures/identity_attack_votes.png
  outputs/figures/agreement_by_identity.png
"""
import duckdb
import numpy as np
import pandas as pd

from agreement import bootstrap_ci, kripp_alpha_binary
from config import (ALL_IDENTITY_COLS, FIG, FLAG_THRESHOLD, IDENTITIES,
                    MENTION_THRESHOLD, PROCESSED, SQL, TAB)
from plotstyle import BLUE, INK_2, ORANGE, plt, style

NICE = {"male": "Male", "female": "Female", "homosexual_gay_or_lesbian": "Gay or lesbian",
        "christian": "Christian", "jewish": "Jewish", "muslim": "Muslim", "black": "Black",
        "white": "White", "psychiatric_or_mental_illness": "Mental illness"}
BASE = "No identity mentioned"


def wilson(p, n, z=1.96):
    """95% Wilson interval for a proportion."""
    p, n = np.asarray(p, float), np.asarray(n, float)
    den = 1 + z**2 / n
    mid = (p + z**2 / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return mid - half, mid + half


def main():
    style()
    con = duckdb.connect()
    con.execute(f"CREATE VIEW comments AS SELECT * FROM '{PROCESSED / 'comments.parquet'}'")
    con.execute(f"CREATE VIEW annotations AS SELECT * FROM '{PROCESSED / 'annotations.parquet'}'")
    present = set(con.execute("SELECT * FROM comments LIMIT 0").df().columns)
    id_cols = [c for c in ALL_IDENTITY_COLS if c in present]
    groups = [g for g in IDENTITIES if g in present]
    conds = {BASE: " AND ".join(f"coalesce({c}, 0) < {MENTION_THRESHOLD}" for c in id_cols)}
    conds |= {NICE.get(g, g): f"{g} >= {MENTION_THRESHOLD}" for g in groups}

    # --- A. Identity-attack rule, comment level -----------------------------------
    group_rows = " UNION ALL ".join(
        f"SELECT '{name}' AS grp, * FROM comments WHERE {cond}" for name, cond in conds.items())
    enf = con.execute((SQL / "04_identity_enforcement.sql").read_text().format(
        flag=FLAG_THRESHOLD, group_rows=group_rows)).df()
    for col in ("any_vote", "majority"):
        enf[f"{col}_ci_low"], enf[f"{col}_ci_high"] = wilson(enf[col], enf["comments"])
    base = enf.set_index("grp").loc[BASE]
    enf["single_reviewer_ratio_vs_base"] = enf["single_reviewer"] / base["single_reviewer"]
    enf.to_csv(TAB / "identity_enforcement.csv", index=False)
    print(enf.round(3).to_string(index=False))

    plot = enf.sort_values("any_vote")
    y = np.arange(len(plot))
    h = 0.38
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.barh(y + h / 2, plot["any_vote"] * 100, height=h - 0.04, color=BLUE,
            label="At least one rater said identity attack")
    ax.barh(y - h / 2, plot["majority"] * 100, height=h - 0.04, color=ORANGE,
            label="A majority of raters agreed")
    for yi, a, m in zip(y, plot["any_vote"], plot["majority"]):
        ax.text(a * 100 + 0.8, yi + h / 2, f"{a:.0%}", va="center", fontsize=8, color=INK_2)
        ax.text(m * 100 + 0.8, yi - h / 2, f"{m:.0%}", va="center", fontsize=8, color=INK_2)
    ax.set_yticks(y, plot["grp"])
    ax.set_xlim(0, 85)
    ax.set_xlabel("% of comments")
    ax.set_title("The identity-attack rule splits raters on identity content")
    ax.legend(loc="lower right", fontsize=8)
    fig.savefig(FIG / "identity_attack_votes.png")
    plt.close(fig)

    # --- B. Rater agreement within each group --------------------------------------
    rows = []
    for name, cond in conds.items():
        for cat in ("toxic", "identity_attack"):
            r = con.execute(f"""SELECT count(*) AS m, sum({cat}) AS k
                                FROM annotations
                                WHERE id IN (SELECT id FROM comments WHERE {cond})
                                GROUP BY id ORDER BY id""").df()
            m, k = r["m"].to_numpy(), r["k"].to_numpy()
            lo, hi = bootstrap_ci(m, k)
            rows.append({"grp": name, "category": cat, "comments": len(r),
                         "alpha": kripp_alpha_binary(m, k), "ci_low": lo, "ci_high": hi})
    agree = pd.DataFrame(rows)
    agree.to_csv(TAB / "agreement_by_identity.csv", index=False)
    print(agree.round(3).to_string(index=False))

    tox = agree[agree.category == "toxic"].sort_values("alpha")
    y = np.arange(len(tox))
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh(y, tox["alpha"], height=0.55,
            color=[ORANGE if g == BASE else BLUE for g in tox.grp])
    ax.errorbar(tox["alpha"], y, xerr=[tox["alpha"] - tox["ci_low"], tox["ci_high"] - tox["alpha"]],
                fmt="none", ecolor=INK_2, lw=1)
    ax.set_yticks(y, [f"{g}  (n={n:,})" for g, n in zip(tox.grp, tox.comments)])
    ax.set_xlabel("Krippendorff's alpha on the overall 'toxic' label (95% CI)")
    ax.set_title("Raters agree least on comments that mention identity groups")
    fig.text(0.01, -0.06, "Orange = comments mentioning no identity group.", fontsize=8, color=INK_2)
    fig.savefig(FIG / "agreement_by_identity.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
