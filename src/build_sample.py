"""Step 0: turn the raw Kaggle CSVs into two small Parquet files.

Usage:
    python src/build_sample.py                 # default: 60,000 comments with rater-level data
    python src/build_sample.py --n-rated 20000 # smaller, faster
"""
import argparse

import duckdb

from config import RAW, PROCESSED, SQL, MAX_RATERS, SEED


def main(n_rated: int) -> None:
    comments_csv = RAW / "all_data.csv"
    annotations_csv = RAW / "toxicity_individual_annotations.csv"
    for f in (comments_csv, annotations_csv):
        if not f.exists():
            raise SystemExit(f"Missing {f}. See data/README.md for download steps.")

    con = duckdb.connect()
    # all_data.csv calls the overall label `toxicity`; train.csv calls it `target`.
    cols = [r[0] for r in con.execute(
        f"DESCRIBE SELECT * FROM read_csv_auto('{comments_csv}', header=true)").fetchall()]
    if "toxicity" not in cols and "target" not in cols:
        raise SystemExit("Expected a `toxicity` or `target` column in the comments file.")

    sql = (SQL / "01_build_sample.sql").read_text().format(
        comments_csv=comments_csv, annotations_csv=annotations_csv,
        n_rated=n_rated, max_raters=MAX_RATERS, seed=SEED)
    con.execute(sql)
    if "toxicity" not in cols:
        con.execute("ALTER TABLE comments RENAME COLUMN target TO toxicity")

    con.execute(f"COPY comments TO '{PROCESSED / 'comments.parquet'}' (FORMAT parquet)")
    con.execute(f"COPY annotations TO '{PROCESSED / 'annotations.parquet'}' (FORMAT parquet)")

    n_c = con.execute("SELECT count(*) FROM comments").fetchone()[0]
    n_a, n_ids, n_w = con.execute(
        "SELECT count(*), count(DISTINCT id), count(DISTINCT worker) FROM annotations").fetchone()
    print(f"comments.parquet:    {n_c:,} identity-labeled comments")
    print(f"annotations.parquet: {n_a:,} rater decisions on {n_ids:,} comments by {n_w:,} raters")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-rated", type=int, default=60_000)
    main(ap.parse_args().n_rated)
