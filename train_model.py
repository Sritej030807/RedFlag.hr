import csv
import json
import math
import os
import random
import re
import sys
from collections import Counter

csv.field_size_limit(min(sys.maxsize, 10_000_000))

DATASET_FILE = "fake_job_postings.csv"
MODEL_FILE = "model.json"
MIN_WORD_COUNT = 3

STOP_WORDS = {
    "the", "and", "for", "you", "your", "are", "with", "this", "that",
    "from", "will", "have", "our", "all", "can", "was", "has", "not",
    "but", "been", "into", "out", "about", "any", "per", "more", "their",
    "who", "they", "them", "its", "also", "other", "such", "may", "able",
    "work", "team", "experience", "company", "skills", "role", "job",
}

def tokenize(text: str) -> list[str]:
    """Turn raw text into clean lowercase tokens.
    Training AND predictions MUST use this exact same function!"""
    raw_tokens = re.findall(r"[a-z]{3,20}", text.lower())
    return [tok for tok in raw_tokens if tok not in STOP_WORDS]
def load_emscad_rows(filepath: str) -> list[dict]:
    """Load real vs fake postings from Kaggle's fake_job_postings.csv."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(
            f"Could not find '{filepath}' inside {os.getcwd()}.\n"
            "Make sure fake_job_postings.csv is in E:\\Hackathon_1\\ next to main.py."
        )

    rows = []
    with open(filepath, mode="r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            flag = (row.get("fraudulent") or "").strip()
            if flag not in {"0", "1"}:
                continue

            combined_text = " ".join([
                row.get("title") or "",
                row.get("company_profile") or "",
                row.get("description") or "",
                row.get("requirements") or "",
                row.get("benefits") or "",
            ]).strip()

            if not combined_text:
                continue

            rows.append({
                "label": "scam" if flag == "1" else "legit",
                "text": combined_text,
            })

    return rows
def stratified_split(rows: list[dict], train_ratio: float = 0.8, seed: int = 42):
    """Split into train/test while keeping the EXACT same scam % in both sets."""
    rng = random.Random(seed)
    scams = [r for r in rows if r["label"] == "scam"]
    legits = [r for r in rows if r["label"] == "legit"]
    rng.shuffle(scams)
    rng.shuffle(legits)

    s_cut = int(len(scams) * train_ratio)
    l_cut = int(len(legits) * train_ratio)

    train_rows = scams[:s_cut] + legits[:l_cut]
    test_rows = scams[s_cut:] + legits[l_cut:]
    return train_rows, test_rows


def train_naive_bayes(rows: list[dict], min_count: int = MIN_WORD_COUNT) -> dict:
    """Learn word counts per class automatically from labeled real postings."""
    raw_scam = Counter()
    raw_legit = Counter()
    scam_docs = 0
    legit_docs = 0

    for row in rows:
        tokens = tokenize(row["text"])
        if row["label"] == "scam":
            scam_docs += 1
            raw_scam.update(tokens)
        else:
            legit_docs += 1
            raw_legit.update(tokens)

    # Keep only words seen at least `min_count` times overall (keeps model.json small & sharp)
    all_words = set(raw_scam) | set(raw_legit)
    vocab = {w for w in all_words if (raw_scam[w] + raw_legit[w]) >= min_count}

    scam_counts = {w: raw_scam[w] for w in vocab if raw_scam[w] > 0}
    legit_counts = {w: raw_legit[w] for w in vocab if raw_legit[w] > 0}

    return {
        "scam_docs": scam_docs,
        "legit_docs": legit_docs,
        "scam_total_words": sum(scam_counts.values()),
        "legit_total_words": sum(legit_counts.values()),
        "vocab_size": len(vocab),
        "scam_counts": scam_counts,
        "legit_counts": legit_counts,
    }


def predict_scam_probability(text: str, model: dict) -> float:
    """Compute scam probability (0.0 to 1.0) using Naive Bayes + Laplace smoothing."""
    tokens = tokenize(text)
    if not tokens:
        return 0.0

    vocab_size = model["vocab_size"]
    scam_counts = model["scam_counts"]
    legit_counts = model["legit_counts"]
    scam_denom = model["scam_total_words"] + vocab_size
    legit_denom = model["legit_total_words"] + vocab_size

    # Start with natural log-priors from the real dataset ratio
    total_docs = model["scam_docs"] + model["legit_docs"]
    log_scam = math.log(model["scam_docs"] / total_docs)
    log_legit = math.log(model["legit_docs"] / total_docs)

    for token in tokens:
        # Ignore words never learned in our vocabulary so junk doesn't skew scores
        if token not in scam_counts and token not in legit_counts:
            continue
        log_scam += math.log((scam_counts.get(token, 0) + 1) / scam_denom)
        log_legit += math.log((legit_counts.get(token, 0) + 1) / legit_denom)

    diff = max(-50.0, min(50.0, log_legit - log_scam))
    return 1.0 / (1.0 + math.exp(diff))


def evaluate(model: dict, test_rows: list[dict], threshold: float = 0.5):
    """Print honest real-world metrics (Precision, Recall, F1 — NOT just accuracy!)."""
    tp = fp = tn = fn = 0
    for row in test_rows:
        prob = predict_scam_probability(row["text"], model)
        pred_scam = prob >= threshold
        actual_scam = row["label"] == "scam"

        if pred_scam and actual_scam:
            tp += 1
        elif pred_scam and not actual_scam:
            fp += 1
        elif not pred_scam and actual_scam:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    accuracy = (tp + tn) / len(test_rows) if test_rows else 0.0

    print("\n=== Held-Out Test Set Results (20% unseen postings) ===")
    print(f"True Positives  (scams caught):     {tp}")
    print(f"False Negatives (scams missed):     {fn}")
    print(f"False Positives (real flagged):     {fp}")
    print(f"True Negatives  (real passed):      {tn}")
    print(f"Accuracy:  {accuracy * 100:.1f}%")
    print(f"Precision: {precision * 100:.1f}%  (when flagged scam, how often right)")
    print(f"Recall:    {recall * 100:.1f}%  (of all real scams, how many caught)")
    print(f"F1-score:  {f1 * 100:.1f}%")


def top_learned_words(model: dict, n: int = 12):
    """Show which words the dataset itself taught us are strongest scam signals."""
    vocab_size = model["vocab_size"]
    scam_denom = model["scam_total_words"] + vocab_size
    legit_denom = model["legit_total_words"] + vocab_size
    all_words = set(model["scam_counts"]) | set(model["legit_counts"])

    scores = []
    for word in all_words:
        # Only rank words appearing often enough in scams to be meaningful
        if model["scam_counts"].get(word, 0) < 15:
            continue
        p_scam = (model["scam_counts"].get(word, 0) + 1) / scam_denom
        p_legit = (model["legit_counts"].get(word, 0) + 1) / legit_denom
        scores.append((word, round(math.log(p_scam / p_legit), 2)))

    scores.sort(key=lambda item: item[1], reverse=True)
    return scores[:n]


def main():
    print(f"Loading {DATASET_FILE}...")
    rows = load_emscad_rows(DATASET_FILE)
    scam_total = sum(1 for r in rows if r["label"] == "scam")
    legit_total = len(rows) - scam_total
    print(f"Loaded {len(rows)} postings ({scam_total} scam, {legit_total} legit)")

    # 1. Stratified 80/20 split -> honest evaluation on unseen data
    train_rows, test_rows = stratified_split(rows, train_ratio=0.8)
    eval_model = train_naive_bayes(train_rows)
    evaluate(eval_model, test_rows, threshold=0.5)

    # 2. Train final model on ALL rows and save compact model.json
    final_model = train_naive_bayes(rows)
    with open(MODEL_FILE, mode="w", encoding="utf-8") as f:
        json.dump(final_model, f)

    size_kb = os.path.getsize(MODEL_FILE) / 1024
    print(f"\nSaved {MODEL_FILE} ({final_model['vocab_size']} words, {size_kb:.1f} KB)")
    print("Top scam-signal words learned from real data:")
    for word, weight in top_learned_words(final_model):
        print(f"  {word}: +{weight}")


if __name__ == "__main__":
    main()