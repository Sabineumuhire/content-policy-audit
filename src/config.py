"""Shared paths and column definitions for the content policy audit."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"            # Kaggle files go here (not committed)
PROCESSED = ROOT / "data" / "processed"
SQL = ROOT / "sql"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
TAB = OUT / "tables"

for p in (PROCESSED, FIG, TAB):
    p.mkdir(parents=True, exist_ok=True)

# Policy categories rated by annotators (comment-level fraction columns in all_data.csv)
COMMENT_ATTRS = ["toxicity", "severe_toxicity", "obscene", "threat",
                 "insult", "identity_attack", "sexual_explicit"]

# Matching columns in toxicity_individual_annotations.csv (one row per rater x comment)
RATER_ATTRS = {"toxicity": "toxic", "severe_toxicity": "severe_toxic",
               "obscene": "obscene", "threat": "threat", "insult": "insult",
               "identity_attack": "identity_attack",
               "sexual_explicit": "sexual_explicit"}

# Identity groups with enough examples to analyze (the competition's evaluation groups)
IDENTITIES = ["male", "female", "homosexual_gay_or_lesbian", "christian",
              "jewish", "muslim", "black", "white",
              "psychiatric_or_mental_illness"]

ALL_IDENTITY_COLS = [
    "male", "female", "transgender", "other_gender", "heterosexual",
    "homosexual_gay_or_lesbian", "bisexual", "other_sexual_orientation",
    "christian", "jewish", "muslim", "hindu", "buddhist", "atheist", "other_religion",
    "black", "white", "asian", "latino", "other_race_or_ethnicity",
    "physical_disability", "intellectual_or_learning_disability",
    "psychiatric_or_mental_illness", "other_disability"]

FLAG_THRESHOLD = 0.5      # a comment is "flagged" if >= 50% of raters said toxic
MENTION_THRESHOLD = 0.5   # an identity is "mentioned" if >= 50% of raters said so
MAX_RATERS = 20           # drop gold/test-question items rated by hundreds of raters
SEED = 2027
