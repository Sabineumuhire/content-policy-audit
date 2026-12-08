-- How the identity-attack rule is applied to comments that mention each identity group.
-- {group_rows} is a UNION ALL of one SELECT per group, built in src/fairness.py.
--   any_vote        at least one rater called it an identity attack
--   majority        at least half the raters did (how a majority-vote system would decide)
--   minority_only   some raters did, but not a majority: the rule was applied inconsistently
--   single_reviewer average share of raters voting "identity attack" = the chance the comment
--                   is actioned if ONE randomly chosen reviewer makes the call
--   unexplained     share of toxic-flagged comments where no subtype reached a majority
WITH groups AS ({group_rows})
SELECT grp,
       count(*)                                                   AS comments,
       avg((toxicity >= {flag})::INT)                              AS flagged_toxic,
       avg((identity_attack > 0)::INT)                             AS any_vote,
       avg((identity_attack >= {flag})::INT)                       AS majority,
       avg((identity_attack > 0 AND identity_attack < {flag})::INT) AS minority_only,
       avg(identity_attack)                                        AS single_reviewer,
       avg(CASE WHEN toxicity >= {flag} THEN
               (greatest(severe_toxicity, obscene, threat, insult,
                         identity_attack, sexual_explicit) < {flag})::INT END) AS unexplained
FROM groups
GROUP BY grp
ORDER BY any_vote DESC;
