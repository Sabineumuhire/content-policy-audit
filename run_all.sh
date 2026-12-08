#!/usr/bin/env bash
# Reproduce the analysis steps. The AI-labeling step is run separately (see README).
set -euo pipefail
cd "$(dirname "$0")"

python src/build_sample.py
python src/agreement.py
python src/fairness.py
python src/llm_label.py sample
echo "AI-labeling step: see 'How to run' in README.md (needs Ollama running locally)."
python src/case_candidates.py
