"""Summarize, classify and extract topics for the filings in datasets/raw/edgar_*.csv.

Same models as the original dataset: sshleifer/distilbart-cnn-12-6 for summaries (max 100 tokens), the
distilbert-base-uncased-finetuned-sst-2-english sentiment model run on each summary, and RAKE on each summary.
Results are appended to the final CSVs one filing at a time, so the script can be stopped and re-run.

    python 6.process_filings.py
"""
import os

import nltk
import pandas as pd
import torch
from rake_nltk import Rake
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer, pipeline

import utils.config as config

SUMMARIZER = "sshleifer/distilbart-cnn-12-6"
CLASSIFIER = "distilbert-base-uncased-finetuned-sst-2-english"
BATCH_SIZE = 3

JOBS = [
    (config.RAW_10K_CSV, config.SUMMARIZED_CSV, config.CLASSIFIED_CSV, config.TOPIC_EXTRACTED_CSV),
    (config.RAW_10Q_CSV, config.SUMMARIZED_10Q_CSV, config.CLASSIFIED_10Q_CSV, config.TOPIC_EXTRACTED_10Q_CSV),
]


def key_columns(df):
    return ["Company", "Year"] + (["Quarter"] if "Quarter" in df else [])


def done_keys(path, keys):
    if not os.path.exists(path):
        return set()
    return set(map(tuple, pd.read_csv(path)[keys].values.tolist()))


def append_row(path, row):
    pd.DataFrame([row]).to_csv(path, mode="a", header=not os.path.exists(path), index=False)


class Processor:
    def __init__(self):
        torch.set_num_threads(os.cpu_count() or 1)
        self.tokenizer = AutoTokenizer.from_pretrained(SUMMARIZER)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(SUMMARIZER).eval()
        self.classifier = pipeline("sentiment-analysis", model=CLASSIFIER)
        self.rake = Rake()

    def summarize(self, texts):
        """Summaries in small batches, which keeps memory under about 2 GB."""
        summaries = []
        for i in range(0, len(texts), BATCH_SIZE):
            batch = self.tokenizer(texts[i:i + BATCH_SIZE], return_tensors="pt", truncation=True, max_length=1024,
                                   padding=True)
            with torch.no_grad():
                out = self.model.generate(**batch, max_length=100, min_length=5, do_sample=False)
            summaries += [s.strip() for s in self.tokenizer.batch_decode(out, skip_special_tokens=True)]
        return summaries

    def process(self, row, sections):
        """Summary, sentiment and topics per section. Sections with no text stay empty."""
        texts = {s: row[s] for s in sections if isinstance(row[s], str) and len(row[s].strip()) > 20}
        summaries = dict(zip(texts, self.summarize(list(texts.values())))) if texts else {}
        sentiment = dict(zip(summaries, self.classifier(list(summaries.values()), truncation=True))) if summaries else {}
        topics = {}
        for name, summary in summaries.items():
            self.rake.extract_keywords_from_text(summary)
            topics[name] = self.rake.get_ranked_phrases_with_scores()
        return summaries, sentiment, topics


def main():
    nltk.download("punkt", quiet=True)
    nltk.download("punkt_tab", quiet=True)
    nltk.download("stopwords", quiet=True)
    processor = None
    for raw_path, summary_path, class_path, topic_path in JOBS:
        if not os.path.exists(raw_path):
            continue
        raw = pd.read_csv(raw_path)
        keys = key_columns(raw)
        sections = [c for c in raw.columns if c not in keys]
        done = done_keys(summary_path, keys)
        for _, row in raw.iterrows():
            key = tuple(row[keys].tolist())
            if key in done:
                continue
            processor = processor or Processor()
            summaries, sentiment, topics = processor.process(row, sections)
            head = dict(zip(keys, key))
            append_row(class_path, {**head, **{s: str(sentiment[s]) if s in sentiment else "" for s in sections}})
            append_row(topic_path, {**head, **{s: str(topics[s]) if s in topics else "" for s in sections}})
            append_row(summary_path, {**head, **{s: summaries.get(s, "") for s in sections}})
            print("done", key, flush=True)


if __name__ == "__main__":
    main()
