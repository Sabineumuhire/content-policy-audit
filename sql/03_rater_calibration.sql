-- How well does each rater agree with the other raters on the same comment?
-- For every decision, compare it to the majority of the *other* raters (leave-one-out),
-- so a rater is never compared against their own vote.
WITH per_item AS (
    SELECT id, count(*) AS m, sum(CAST(toxic AS INTEGER)) AS k
    FROM annotations
    GROUP BY id
    HAVING count(*) >= 3
),
scored AS (
    SELECT a.worker,
           CAST(a.toxic AS INTEGER)                              AS vote,
           (p.k - CAST(a.toxic AS INTEGER)) / (p.m - 1.0)        AS others_share_toxic
    FROM annotations a
    JOIN per_item p USING (id)
)
SELECT worker,
       count(*)                                                   AS n_decisions,
       avg(vote)                                                  AS flag_rate,
       avg(CASE WHEN others_share_toxic = 0.5 THEN NULL           -- tie among others: skip
                WHEN (others_share_toxic > 0.5) = (vote = 1) THEN 1.0
                ELSE 0.0 END)                                     AS agreement_with_peers
FROM scored
GROUP BY worker;
