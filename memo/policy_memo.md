# Memo: Where a harassment policy breaks down, and how to fix it

**To:** Content Ecosystem policy team
**From:** Sabine Umuhire
**Data:** 425,083 crowd-labeled public comments (Civil Comments / Jigsaw); 308,820 individual
rater decisions on a 54,280-comment sample; a 400-comment policy test run with an open-weight AI reviewer

## Bottom line
The policy is applied least consistently where creators are most exposed: comments that discuss
identity. For a comment mentioning Black or gay people, whether it's treated as an identity attack
depends largely on which reviewer sees it. A more detailed rewrite of the rule made this *worse*
for an AI reviewer, because its list of protected attributes worked like a keyword trigger.
**Policy text needs to be tested like a measurement instrument before it ships, and identity
content needs its own control point in enforcement.**

## Finding 1: No category can be enforced consistently as written
- Rater agreement (Krippendorff's alpha) ranges from **0.01** ("severely toxic") to **0.22** (overall
  toxic). All are far below **0.667**, the lowest level usually accepted for tentative conclusions.
- **16%** of comments are split decisions on the overall toxic label (30–70% of raters said toxic).
- In **19–27%** of comments that a majority flagged as toxic (depending on the group mentioned), raters
  agreed on no specific reason (insult, threat, identity attack, obscenity, or sexual content).

## Finding 2: Outcomes depend on the reviewer
- Among 2,167 raters with 50+ decisions, a rater at the 10th percentile flags about **3%** of
  comments and one at the 90th percentile about **35%**: a tenfold spread on comparable work.
- The median rater matches peers 84% of the time. That looks reassuring only because most comments
  are obviously fine; chance-corrected agreement tells the real story.

## Finding 3: Inconsistency concentrates on identity content
| Comments mentioning... | Agreement on "toxic" (alpha) | ≥1 rater: identity attack | Majority: identity attack | Single-reviewer action rate |
|---|---|---|---|---|
| No identity group | 0.25 | 8% | 0.2% | 1.4% |
| Black people | 0.12 | 71% | 18% | 24% |
| Gay or lesbian people | 0.12 | 71% | 16% | 24% |
| White people | 0.12 | 69% | 14% | 22% |
| Muslim people | 0.14 | 65% | 13% | 20% |

More than half of these comments (51–55%) drew an identity-attack vote from some raters but not from
a majority. Some of that is real attacks, but a minority-only share this large shows the rule doesn't
tell reviewers where discussion ends and attack begins.

## Finding 4: A more detailed rule made an AI reviewer over-enforce more
An open-weight model (Llama 3.2, 3B, run locally) labeled the same 400 comments under the original
one-line standard (v0) and a structured rewrite with numbered rules and explicit exceptions (v1).

| | v0 one-line standard | v1 structured rules |
|---|---|---|
| Agreement with raters (Cohen's kappa) | 0.29 | 0.20 |
| False flags: identity mentions no rater saw as an attack | 47% | **65%** |
| False flags: clearly fine comments | 45% | 49% |
| Catches: clearly violating comments | 92% | 87% |

- On the 100 identity mentions, v1 **added 24 false flags and removed 6** (exact McNemar test,
  p = 0.001). Agreement fell by 0.09 (95% CI −0.16 to −0.01).
- v1 cited the identity-attack rule in **85%** of its flags, mostly by repeating the rule's own wording
  back ("…because of a protected attribute…"). The list of protected attributes acted as a trigger,
  and the "mentioning an identity is not a violation" exception, placed lower in the policy, was ignored.
- A 3B model is a weak reviewer, so the absolute rates aren't the point. The point is that wording that
  reads better on paper performed worse in practice, in the same direction as the human raters.

## Recommendations

**1. Pilot-test policy wording the way you'd validate a survey instrument.**
Before a rule ships, run it on a fixed gold set of past cases (clear, contested, and identity-mention
cases), measure reviewer agreement, and require a minimum agreement level for launch. Finding 4 shows a
rewrite can look clearer and still perform worse. Only testing catches that.

**2. Rewrite the identity-attack rule as a decision sequence, with exceptions first.**
Reviewers should answer in order: (a) Is a person or group the *target*? (b) What *claim* is made about
them? (c) Is the claim demeaning *because of* a protected attribute? Lead with what is *not* a violation
(mentioning or discussing an identity, including one's own) and drop the attribute list as a lookup
table. This is the v2 to test next against the same 400 comments.

**3. Treat identity content as a critical control point in enforcement.**
As in food-safety quality systems, put the strongest check at the step where failures concentrate.
Route identity-mention cases to two-reviewer agreement, or escalate when reviewers split. Log every
reversal, and review the logged cases for root causes on a regular cycle, feeding fixes back into the policy text.

**4. Run reviewer calibration as a program, and measure whether training works.**
Track each reviewer's chance-corrected agreement monthly. Use the split-decision cases from the case
library for targeted recalibration of outliers (the 3% vs. 35% flag-rate tails), and evaluate training
with pre/post agreement on held-out cases, not with completion rates.

**5. Bring affected creators into drafting identity rules.**
The communities whose discussions are most often caught by this rule are the best source of the edge
cases the policy misses. A standing creator advisory panel, consulted before each revision, makes the
rule fairer and easier to defend publicly.

**6. Report four governance metrics monthly.**
Per-category agreement (alpha); the minority-only identity-attack share; the single-reviewer action-rate
gap by group; and, for any automated reviewer, the false-flag rate on identity mentions, broken out by group.

## Limitations
Crowd raters ≠ platform enforcement decisions; 2015–2017 English news comments ≠ short-video content;
only identity-labeled comments are analyzed; the AI reviewer is one small open-weight model run once at
temperature 0, so Finding 4 shows a risk to test for, not a general law about policy wording.
