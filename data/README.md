# Data

Raw data is **not committed** (size, and the competition's terms). To reproduce:

1. Sign in to Kaggle and open the
   [Jigsaw Unintended Bias in Toxicity Classification](https://www.kaggle.com/competitions/jigsaw-unintended-bias-in-toxicity-classification/data)
   data page. Accept the competition rules if prompted.
2. Download `all_data.csv` and `toxicity_individual_annotations.csv` (or "Download All" and unzip).
3. Put both files in `data/raw/`.
4. Run `python src/build_sample.py`. It writes two small Parquet files to `data/processed/`
   that every later step reads.

**About the data.** About 2 million public comments from the Civil Comments platform
(2015–2017, English-language news sites). Jigsaw had up to 10 crowd raters label each
comment for toxicity and six subtypes; a subset was also labeled for which identity groups the
comment mentions. `toxicity_individual_annotations.csv` holds each rater's individual decision.
The text contains offensive language.
