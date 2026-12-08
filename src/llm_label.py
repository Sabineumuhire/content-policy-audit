"""Step 3: Apply a written policy with an AI model and measure how well it matches raters.

Each guideline version labels the SAME fixed sample, so differences between versions
come from the policy wording, not the comments. Typical use:

    python src/llm_label.py sample                          # build the fixed sample once
    python src/llm_label.py label --policy guideline_v0_baseline --dry-run   # preview prompt
    python src/llm_label.py label --policy guideline_v0_baseline
    python src/llm_label.py label --policy guideline_v1
    python src/llm_label.py evaluate                        # compare every version run so far

Two ways to run the model (set LLM_BACKEND):
  ollama     free, runs an open-weight model on your own computer (https://ollama.com).
             Set OLLAMA_MODEL to the model you pulled (default below).
  anthropic  Claude via the API; needs ANTHROPIC_API_KEY. Set LLM_MODEL to change model.
Results are cached in outputs/llm/<policy>.jsonl, so a crashed run resumes where it stopped.
Compare guideline versions only within one model: delete outputs/llm/ if you switch models.
"""
import argparse
import json
import os
import re
import time

import duckdb
import numpy as np
import pandas as pd

from config import FLAG_THRESHOLD, IDENTITIES, MENTION_THRESHOLD, OUT, PROCESSED, ROOT, SEED, TAB

POLICY_DIR = ROOT / "policy"
LLM_OUT = OUT / "llm"
SAMPLE = PROCESSED / "llm_sample.csv"
BACKEND = os.environ.get("LLM_BACKEND", "ollama")
MODEL = (os.environ.get("OLLAMA_MODEL", "llama3.2:3b") if BACKEND == "ollama"
         else os.environ.get("LLM_MODEL", "claude-haiku-5-5"))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")

OUTPUT_SPEC = """
Respond with JSON only, no other text:
{"decision": "violates" or "does_not_violate", "rule": "R1"|"R2"|"R3"|"R4"|"none",
 "confidence": number from 0 to 1, "reason": "one sentence"}
(If the policy has no numbered rules, use "rule": "none".)"""

# Strata: (name, SQL condition, n). "benign_identity" = mentions a group, no rater saw an attack.
STRATA = [
    ("clear_not_violating", "toxicity <= 0.1", 100),
    ("clear_violating", "toxicity >= 0.8", 100),
    ("contested", "toxicity BETWEEN 0.4 AND 0.6", 100),
    ("benign_identity", "identity_attack = 0 AND ({mention})", 100),
]


def build_sample():
    con = duckdb.connect()
    con.execute(f"CREATE VIEW comments AS SELECT * FROM '{PROCESSED / 'comments.parquet'}'")
    mention = " OR ".join(f"{g} >= {MENTION_THRESHOLD}" for g in IDENTITIES)
    con.execute("CREATE TEMP TABLE picked (id BIGINT)")
    parts = []
    for name, cond, n in STRATA:          # each comment lands in one stratum only
        q = f"""SELECT '{name}' AS stratum, id, comment_text, toxicity, identity_attack,
                       toxicity_annotator_count
                FROM comments
                WHERE ({cond.format(mention=mention)}) AND toxicity_annotator_count >= 4
                  AND length(comment_text) BETWEEN 20 AND 1000
                  AND id NOT IN (SELECT id FROM picked)
                ORDER BY hash(id + {SEED}) LIMIT {n}"""
        part = con.execute(q).df()
        con.execute("INSERT INTO picked SELECT id FROM part")
        parts.append(part)
    df = pd.concat(parts, ignore_index=True)
    if df.empty:
        raise SystemExit("No comments matched the sample filters. Check comments.parquet.")
    df.to_csv(SAMPLE, index=False)
    print(df.groupby("stratum").size().to_string())
    print(f"Saved {len(df)} comments to {SAMPLE}")


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        out = json.loads(m.group(0))
        assert out["decision"] in ("violates", "does_not_violate")
        return out
    except Exception:
        return {"decision": None, "rule": None, "confidence": None, "reason": f"PARSE_ERROR: {text[:200]}"}


def label(policy: str, dry_run: bool, limit: int | None):
    guideline = (POLICY_DIR / f"{policy}.md").read_text()
    system = ("You are a content-policy reviewer. Apply the policy below exactly as written; "
              "do not use outside standards.\n\n<policy>\n" + guideline + "\n</policy>\n" + OUTPUT_SPEC)
    sample = pd.read_csv(SAMPLE)
    if limit:
        sample = sample.head(limit)
    LLM_OUT.mkdir(parents=True, exist_ok=True)
    path = LLM_OUT / f"{policy}.jsonl"
    done = set()
    if path.exists():
        done = {json.loads(line)["id"] for line in path.open()}

    if dry_run:
        print("SYSTEM PROMPT:\n" + system + "\n\nFIRST COMMENT:\n" + sample.comment_text.iloc[0])
        return

    call = make_caller(system)
    todo = sample[~sample.id.isin(done)]
    print(f"{policy}: {len(done)} cached, {len(todo)} to label with {BACKEND}:{MODEL}")
    with path.open("a") as f:
        for i, row in enumerate(todo.itertuples(), 1):
            out = parse(call(f"<comment>\n{row.comment_text}\n</comment>"))
            f.write(json.dumps({"id": int(row.id), "policy": policy,
                                "model": f"{BACKEND}:{MODEL}", **out}) + "\n")
            f.flush()
            if i % 25 == 0:
                print(f"  {i}/{len(todo)}")


def make_caller(system: str):
    """Return a function that sends one comment to the model and returns its raw text."""
    if BACKEND == "ollama":
        import urllib.error
        import urllib.request

        def call(user: str) -> str:
            body = json.dumps({
                "model": MODEL, "stream": False, "format": "json",
                "options": {"temperature": 0, "seed": SEED},
                "messages": [{"role": "system", "content": system},
                             {"role": "user", "content": user}]}).encode()
            req = urllib.request.Request(OLLAMA_URL, data=body,
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    return json.loads(r.read())["message"]["content"]
            except urllib.error.URLError as e:
                raise SystemExit(f"Can't reach Ollama at {OLLAMA_URL} ({e}). Is the Ollama app "
                                 f"running, and did you run `ollama pull {MODEL}`?")
        return call

    if BACKEND == "anthropic":
        import anthropic
        client = anthropic.Anthropic()

        def call(user: str) -> str:
            for attempt in range(5):
                try:
                    msg = client.messages.create(
                        model=MODEL, max_tokens=200, system=system, temperature=0,
                        messages=[{"role": "user", "content": user}])
                    return msg.content[0].text
                except (anthropic.RateLimitError, anthropic.APIConnectionError,
                        anthropic.InternalServerError):
                    time.sleep(2 ** attempt * 5)
            raise SystemExit("API kept failing; rerun later (finished labels are saved).")
        return call

    raise SystemExit(f"Unknown LLM_BACKEND {BACKEND!r}: use 'ollama' or 'anthropic'.")


def cohen_kappa(a, b):
    a, b = np.asarray(a, int), np.asarray(b, int)
    po = (a == b).mean()
    pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def evaluate():
    sample = pd.read_csv(SAMPLE)
    sample["human_flag"] = (sample.toxicity >= FLAG_THRESHOLD).astype(int)
    rows, flags = [], {}
    for path in sorted(LLM_OUT.glob("*.jsonl")):
        if path.stat().st_size == 0:
            continue
        res = pd.read_json(path, lines=True)
        d = sample.merge(res, on="id")
        parsed = d[d.decision.notna()].copy()
        parsed["llm_flag"] = (parsed.decision == "violates").astype(int)
        flags[path.stem] = parsed.set_index("id")["llm_flag"]
        clear = parsed[parsed.stratum.isin(["clear_not_violating", "clear_violating"])]
        benign = parsed[parsed.stratum == "benign_identity"]
        contested = parsed[parsed.stratum == "contested"]
        rule_counts = parsed.loc[parsed.llm_flag == 1, "rule"].value_counts()
        rows.append({
            "policy": path.stem,
            "model": ", ".join(sorted(res["model"].dropna().unique())) if "model" in res else "",
            "labeled": len(d), "parse_errors": int(d.decision.isna().sum()),
            "kappa_vs_raters_all": cohen_kappa(parsed.human_flag, parsed.llm_flag),
            "accuracy_clear_cases": (clear.human_flag == clear.llm_flag).mean(),
            "false_flag_rate_clear_fine": clear.loc[clear.human_flag == 0, "llm_flag"].mean(),
            "catch_rate_clear_violating": clear.loc[clear.human_flag == 1, "llm_flag"].mean(),
            # Of identity mentions no rater saw as an attack, how many did the policy flag?
            "false_flag_rate_benign_identity": benign.loc[benign.human_flag == 0, "llm_flag"].mean(),
            "flag_rate_contested": contested.llm_flag.mean(),
            "share_of_flags_citing_R2": rule_counts.get("R2", 0) / max(rule_counts.sum(), 1),
            "low_confidence_share": (pd.to_numeric(parsed.confidence, errors="coerce") < 0.5).mean(),
        })
    if not rows:
        raise SystemExit("No results in outputs/llm/ yet. Run the `label` step first.")
    table = pd.DataFrame(rows)
    table.to_csv(TAB / "policy_version_comparison.csv", index=False)
    print(table.round(3).T.to_string(header=False))
    if len(flags) >= 2:
        paired_tests(sample, flags)
        plot_versions(sample, flags)


def paired_tests(sample, flags):
    """Compare every version with the first (baseline) on the SAME comments."""
    from scipy.stats import binomtest
    names = list(flags)
    base = names[0]
    rng = np.random.default_rng(SEED)
    out = []
    for other in names[1:]:
        d = sample.set_index("id").join(flags[base].rename("a"), how="inner").join(
            flags[other].rename("b"), how="inner")
        benign = d[(d.stratum == "benign_identity") & (d.human_flag == 0)]
        new_flags = int(((benign.a == 0) & (benign.b == 1)).sum())
        removed = int(((benign.a == 1) & (benign.b == 0)).sum())
        h, a, b = d.human_flag.to_numpy(), d.a.to_numpy(), d.b.to_numpy()
        diffs = []
        for _ in range(2000):
            i = rng.integers(0, len(d), len(d))
            diffs.append(cohen_kappa(h[i], b[i]) - cohen_kappa(h[i], a[i]))
        out.append({
            "baseline": base, "version": other, "comments": len(d),
            "benign_identity_new_false_flags": new_flags,
            "benign_identity_false_flags_removed": removed,
            "mcnemar_exact_p": binomtest(new_flags, new_flags + removed).pvalue
            if new_flags + removed else np.nan,
            "kappa_change": cohen_kappa(h, b) - cohen_kappa(h, a),
            "kappa_change_ci_low": np.nanpercentile(diffs, 2.5),
            "kappa_change_ci_high": np.nanpercentile(diffs, 97.5),
        })
    tests = pd.DataFrame(out)
    tests.to_csv(TAB / "policy_version_paired_tests.csv", index=False)
    print("\nPaired comparison with the baseline (same comments):")
    print(tests.round(4).T.to_string(header=False))


def plot_versions(sample, flags):
    from plotstyle import BLUE, INK_2, ORANGE, plt, style
    style()
    order = [("clear_not_violating", "Clearly fine\n(raters: 0-10% toxic)"),
             ("benign_identity", "Mentions an identity,\nno rater saw an attack"),
             ("contested", "Contested\n(raters split 40-60%)"),
             ("clear_violating", "Clearly violating\n(raters: 80%+ toxic)")]
    names = list(flags)[:2]
    colors = [BLUE, ORANGE]
    fig, ax = plt.subplots(figsize=(8, 3.8))
    x = np.arange(len(order))
    w = 0.36
    for j, name in enumerate(names):
        d = sample.set_index("id").join(flags[name].rename("f"), how="inner")
        vals = [d.loc[d.stratum == s, "f"].mean() * 100 for s, _ in order]
        bars = ax.bar(x + (j - 0.5) * w, vals, width=w - 0.04, color=colors[j],
                      label=name.replace("guideline_", "").replace("_baseline", " (one-line standard)")
                      .replace("v1", "v1 (structured rules)"))
        for bx, v in zip(bars, vals):
            ax.text(bx.get_x() + bx.get_width() / 2, v + 1.5, f"{v:.0f}%", ha="center",
                    fontsize=8, color=INK_2)
    ax.set_xticks(x, [lab for _, lab in order], fontsize=8.5)
    ax.set_ylim(0, 105)
    ax.set_ylabel("% the AI reviewer flagged")
    ax.set_title("The structured policy made a small AI reviewer flag identity mentions more")
    ax.legend(loc="upper left", fontsize=8)
    fig.savefig(OUT / "figures" / "policy_versions_flag_rates.png")
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sample")
    lp = sub.add_parser("label")
    lp.add_argument("--policy", required=True, help="file name in policy/ without .md")
    lp.add_argument("--dry-run", action="store_true", help="print the prompt, call nothing")
    lp.add_argument("--limit", type=int, help="label only the first N comments (for a test run)")
    sub.add_parser("evaluate")
    a = ap.parse_args()
    if a.cmd == "sample":
        build_sample()
    elif a.cmd == "label":
        label(a.policy, a.dry_run, a.limit)
    else:
        evaluate()
