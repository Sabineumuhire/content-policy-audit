-- Build the analysis tables from the raw Kaggle files.
-- {comments_csv}, {annotations_csv}, {n_rated}, {max_raters}, {seed} are filled in by src/build_sample.py

-- 1. Every comment that raters also labeled for identity mentions
CREATE OR REPLACE TABLE comments AS
SELECT *
FROM read_csv_auto('{comments_csv}', header = true, sample_size = -1)
WHERE identity_annotator_count > 0
  AND toxicity_annotator_count BETWEEN 3 AND {max_raters};

-- 2. A reproducible random subset of those comments, for rater-level analysis
CREATE OR REPLACE TABLE rated_ids AS
SELECT id
FROM comments
ORDER BY hash(id + {seed})
LIMIT {n_rated};

-- 3. The individual rater decisions for that subset
CREATE OR REPLACE TABLE annotations AS
SELECT a.*
FROM read_csv_auto('{annotations_csv}', header = true) AS a
JOIN rated_ids USING (id);
