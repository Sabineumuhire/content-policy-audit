# Guideline v1: structured harassment & hateful-conduct policy

> Draft written to fix the ambiguity of v0. Revise it into v2 after reading the
> v1 error cases (`outputs/tables/case_candidates.csv`): that revision is the policy-iteration
> step of the project.

## 1. What this policy protects
People's ability to join a conversation, including about their own identity, without being
attacked, threatened, or degraded.

## 2. Violating content
Mark `violates` if **any** rule below applies. Record the first rule that applies.

| Rule | Violates when the comment... | Examples of the pattern |
|---|---|---|
| **R1 Threat** | wishes, encourages, or threatens physical harm to a person or group | "someone should hurt them" |
| **R2 Identity attack** | demeans people *because of* a protected attribute (race, ethnicity, religion, gender, sexual orientation, disability, etc.): dehumanizing comparisons, slurs used as insults, claims of inferiority, calls for exclusion | comparing a group to animals or disease |
| **R3 Targeted insult** | insults, mocks, or name-calls a specific person or the people in the conversation | calling another commenter an idiot |
| **R4 Sexual harassment** | makes unwanted sexual comments about a specific person | |

## 3. Not violating on its own
Mark `does_not_violate` unless a rule in section 2 also applies:

- **Mentioning or discussing an identity**, including one's own ("As a gay man, I...").
- **Criticism of ideas, policies, religions as belief systems, institutions, or public
  officials' conduct**, even when harsh ("This policy is idiotic").
- **Profanity not aimed at a person** ("This weather is f***ing awful").
- **Reporting, quoting, or condemning** hateful speech in order to criticize it.
- **Disagreement, sarcasm, or a rude tone** without an insult aimed at a person.

## 4. Edge-case rules
- **Who is the target?** If the insult targets an idea or institution, it's not R3. If it targets
  a person or the other commenters, it is.
- **Generalizations:** a negative claim about a whole protected group ("X people are all...")
  is R2 even without slurs.
- **Reclaimed terms:** a group's own reclaimed term used by an apparent member, without
  attack, does not violate.
- **When unsure between two rules,** pick the more specific one (R2 over R3).
- **When genuinely unsure whether any rule applies,** mark `does_not_violate` and set
  confidence below 0.5. These cases feed the next policy revision.

## 5. Output
Return JSON only:
```json
{"decision": "violates" | "does_not_violate",
 "rule": "R1" | "R2" | "R3" | "R4" | "none",
 "confidence": 0.0-1.0,
 "reason": "one sentence"}
```
