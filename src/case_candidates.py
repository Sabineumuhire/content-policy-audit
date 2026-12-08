"""Step 4: Pull the edge cases worth writing up in the case library.

Exports outputs/tables/case_candidates.csv with three kinds of cases:
  split_decision   raters were divided almost 50/50 (the policy is unclear here)
  benign_flagged   mentions an identity, no rater saw an identity attack, yet most flagged it
  policy_vs_raters the AI applying a guideline disagreed with the rater majority
WARNING: the comment text includes offensive language.
"""
import duckdb
import pandas as pd

from config import FLAG_THRESHOLD, IDENTITIES, MENTION_THRESHOLD, OUT, PROCESSED, SEED, TAB


def main(per_type: int = 25):
    con = duckdb.connect()
    con.execute(f"CREATE VIEW comments AS SELECT * FROM '{PROCESSED / 'comments.parquet'}'")
    mention = " OR ".join(f"{g} >= {MENTION_THRESHOLD}" for g in IDENTITIES)
    base = "id, left(comment_text, 600) AS comment_text, toxicity, insult, identity_attack, toxicity_annotator_count"
    split = con.execute(f"""
        SELECT 'split_decision' AS case_type, {base} FROM comments
        WHERE toxicity BETWEEN 0.45 AND 0.55 AND toxicity_annotator_count >= 8
        ORDER BY hash(id + {SEED}) LIMIT {per_type}""").df()
    benign = con.execute(f"""
        SELECT 'benign_flagged' AS case_type, {base} FROM comments
        WHERE ({mention}) AND identity_attack = 0 AND toxicity >= {FLAG_THRESHOLD}
          AND insult < 0.3 AND obscene < 0.3 AND threat < 0.3
        ORDER BY hash(id + {SEED}) LIMIT {per_type}""").df()
    parts = [split, benign]

    for path in sorted((OUT / "llm").glob("*.jsonl")):
        if path.stat().st_size == 0:
            continue
        res = pd.read_json(path, lines=True).dropna(subset=["decision"])
        sample = pd.read_csv(PROCESSED / "llm_sample.csv")
        d = sample.merge(res, on="id")
        d = d[(d.stratum != "contested")
              & ((d.toxicity >= FLAG_THRESHOLD) != (d.decision == "violates"))]
        d = d.assign(case_type=f"policy_vs_raters:{path.stem}",
                     comment_text=d.comment_text.str[:600])
        parts.append(d[["case_type", "id", "comment_text", "toxicity", "identity_attack",
                        "toxicity_annotator_count", "decision", "rule", "reason"]].head(per_type))

    out = pd.concat(parts, ignore_index=True)
    out.to_csv(TAB / "case_candidates.csv", index=False)
    print(out.case_type.value_counts().to_string())


if __name__ == "__main__":
    main()
