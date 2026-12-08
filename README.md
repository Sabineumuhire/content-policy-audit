# Content Policy Audit: Consistency, Fairness, and Policy Iteration

**Is a moderation policy applied consistently, fairly to the people it governs, and clearly enough to enforce?**
This project audits 425,083 crowd-labeled public comments, including 308,820 individual rater
decisions, to find where a content policy breaks down. It then rewrites the policy and tests
whether the rewrite is easier to apply.

**Tools:** SQL (DuckDB), Python (pandas, NumPy, matplotlib), and an open-weight LLM (run locally with Ollama) used as a policy reviewer.
**Policy memo:** [`memo/policy_memo.md`](memo/policy_memo.md)

---

## Key findings

**1. No category of the policy is applied consistently.** Krippendorff's alpha ranges from 0.01
("severely toxic") to 0.22 (overall "toxic"). That is far below 0.667, the lowest level usually
accepted for drawing even tentative conclusions from labels. In 16% of comments, raters were split
on the overall toxic label (30–70% said toxic).

![Agreement by category](outputs/figures/agreement_by_category.png)

**2. Outcomes depend heavily on which rater you get.** Among 2,167 raters with 50+ decisions, a rater at the 10th
percentile flags about 3% of comments and one at the 90th percentile about 35%: a tenfold spread on
comparable work. The median rater matches their peers 84% of the time, but because most comments are
clearly fine, raw agreement overstates consistency. That is why the chance-corrected alpha above is so low.

**3. Inconsistency concentrates on comments that mention identity groups.**
- On comments mentioning Black, White, gay or lesbian, or Muslim people, agreement on "toxic" is about
  **half** the baseline (alpha 0.12–0.14 vs. 0.25 for comments that mention no group; 95% CIs do not overlap).
- In **71%** of comments mentioning Black or gay/lesbian people, at least one rater called the comment an
  identity attack, but a majority agreed in only 16–18%. For comments that mention no group, the figures are 8% and 0.2%.
- If a single randomly chosen reviewer made each call, a comment mentioning Black people would be
  actioned as an identity attack **24%** of the time, vs. **1.4%** for comments that mention no group.
  How much of that gap is real attacks and how much is over-enforcement is exactly what the policy
  text fails to settle.

![Identity-attack votes](outputs/figures/identity_attack_votes.png)
![Agreement by identity group](outputs/figures/agreement_by_identity.png)

**4. About one in five flagged comments has no articulable reason.** Among comments a majority flagged as
toxic, 19–27% (depending on the group) had no specific subcategory (insult, threat, identity attack,
obscenity, sexual content) that a majority agreed on. That is a sign the overall standard is doing
work the specific rules don't explain.

**5. A more detailed rule made an AI reviewer over-enforce more.** An open-weight model (Llama 3.2 3B,
run locally) labeled the same 400 comments under the original one-line standard (v0) and a structured
rewrite (v1). Under v1, false flags on identity mentions that no rater saw as an attack rose from
**47% to 65%** (24 new false flags vs. 6 removed; exact McNemar p = 0.001), and agreement with raters fell
(kappa 0.29 to 0.20; change 95% CI −0.16 to −0.01). v1 cited the identity-attack rule in 85% of its flags,
mostly by repeating the rule's wording: its list of protected attributes acted as a keyword trigger,
and the exceptions listed lower down were ignored. Wording that reads better on paper can perform worse,
which is why policy text should be tested before it ships.

![Policy versions](outputs/figures/policy_versions_flag_rates.png)

**Next:** v2 restructures the identity-attack rule as a decision sequence (target → claim → *because of*
an attribute), with exceptions first, and is tested on the same 400 comments.

---

## Questions and methods

| # | Question | Policy angle | Method |
|---|---|---|---|
| 1 | Which policy categories do raters disagree on most? | Where is the text too ambiguous to enforce? | Krippendorff's alpha per category, bootstrap 95% CIs |
| 2 | How much do individual raters drift from their peers? | Who needs recalibration or retraining? | Each rater's agreement with the leave-one-out majority; spread of flag rates |
| 3 | Is the policy applied less consistently to comments that mention identity groups? | Creator fairness | Alpha within each group; how often the identity-attack rule is invoked by one rater vs. a majority |
| 4 | Is a structured, rule-based policy applied more consistently than a one-line standard? | Policy iteration and training effectiveness | The same 400 comments (100 each: clearly fine, clearly violating, contested, identity mentions no rater saw as an attack) labeled by an AI reviewer under each version at temperature 0: Cohen's kappa vs. raters with bootstrap CI, exact McNemar test on paired false flags |

**A note on method.** An earlier version of question 3 compared flag rates for "benign" identity
mentions, with benign defined as "no rater flagged an identity attack." That conditions on the same
raters' votes, which biases the comparison: the filter kept 92% of baseline comments but only about 30% of
comments mentioning Black, Muslim, or gay people. Measuring disagreement directly avoids the problem.

## Definitions

- **Flagged:** at least 50% of a comment's raters marked it toxic.
- **Mentions an identity:** at least 50% of identity raters said the comment mentions that group.
- **Split decision:** 30–70% of raters applied the label.
- Comments rated by more than 20 raters (the platform's quality-control test questions) are excluded.

## Repository structure

```
sql/                        analysis queries (DuckDB)
  01_build_sample.sql         raw CSVs -> analysis tables
  02_item_counts.sql          per-comment rater counts for agreement statistics
  03_rater_calibration.sql    each rater vs. the other raters' majority
  04_identity_enforcement.sql identity-attack rule by identity group
src/
  build_sample.py             step 0: data/processed/*.parquet
  agreement.py                questions 1-2
  fairness.py                 question 3
  llm_label.py                question 4: sample -> label -> evaluate
  case_candidates.py          export edge cases for the case library (contains raw text; not committed)
policy/
  guideline_v0_baseline.md    the original one-line standard (paraphrased)
  guideline_v1.md             structured rules + edge-case guidance
  case_library.md             abstracted edge cases -> proposed policy fixes
memo/policy_memo.md         findings and recommendations
outputs/                    figures and tables
```

## How to run

```bash
pip install -r requirements.txt
# put the Kaggle files in data/raw/ (see data/README.md)
bash run_all.sh                     # steps 0-2 + case export, about a minute
```

**AI-labeling step (question 4): free, runs locally.** Install [Ollama](https://ollama.com),
then:

```bash
ollama pull llama3.2:3b             # about 2 GB; use llama3.1:8b on a Mac with 16 GB+ memory
export OLLAMA_MODEL=llama3.2:3b     # match the model you pulled
python src/llm_label.py label --policy guideline_v0_baseline
python src/llm_label.py label --policy guideline_v1
python src/llm_label.py evaluate
```

To use Claude instead: `export LLM_BACKEND=anthropic ANTHROPIC_API_KEY=...`.
Compare guideline versions only within one model.

## Limitations

- Crowd raters' judgments stand in for a policy; they are not a platform's actual enforcement decisions.
- Comments come from English-language news sites in 2015–2017, not short-video platforms.
- Only comments that Jigsaw sent for identity labeling are analyzed. That subset is not a random
  sample of all comments.
- Rater-level analyses use a reproducible random sample of 54,280 comments (from 60,000 drawn; the rest had no
  individual-rater records).
- Higher identity-attack votes on identity mentions partly reflect real attacks, which also mention groups. The
  finding is about *disagreement*, not about a precise over-enforcement rate.
- The AI reviewer is one small open-weight model (3B), run once at temperature 0. Finding 5 shows a risk to
  test for, not a general law about policy wording; a stronger model may respond differently.
- v0 doesn't ask the model for calibrated confidence the way v1 does, so the low-confidence shares aren't comparable.

## Data

Jigsaw / Conversation AI, *Jigsaw Unintended Bias in Toxicity Classification* (Kaggle, 2019),
built on the Civil Comments public archive. The raw text contains offensive language and is not
redistributed here.
