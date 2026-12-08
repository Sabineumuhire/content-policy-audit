-- For every comment x policy category: how many raters judged it, and how many flagged it.
-- These per-item counts are all Krippendorff's alpha needs for a yes/no label.
WITH long AS (
    UNPIVOT annotations
    ON toxic, severe_toxic, obscene, threat, insult, identity_attack, sexual_explicit
    INTO NAME category VALUE flagged
)
SELECT id,
       category,
       count(*)                     AS n_raters,
       sum(CAST(flagged AS INTEGER)) AS n_flagged
FROM long
WHERE flagged IS NOT NULL
GROUP BY id, category
ORDER BY category, id;
