"""Compare the web encoder against saved aggregate notebook metrics."""

import csv
import numpy as np
from router import ROOT, bundle, embed
from sklearn.metrics import f1_score

if __name__ == "__main__":
    with (ROOT / "banking_data/test.csv").open(encoding="utf-8") as f:
        data = list(csv.DictReader(f))
    x = np.vstack([embed(" ".join(row["text"].split())) for row in data])
    y = np.array([row["category"] for row in data])
    classifier = bundle["classifier"]
    p = classifier.predict_proba(x)
    labels = classifier.classes_[p.argmax(axis=1)]
    accepted = p.max(axis=1) > bundle["confidence_threshold"]
    metrics = [
        (labels == y).mean(),
        f1_score(y, labels, average="macro"),
        accepted.mean(),
        (labels[accepted] == y[accepted]).mean(),
    ]
    print(len(y), "accuracy, macro F1, coverage, precision on accepted", metrics)
    np.testing.assert_allclose(
        metrics, [0.927597, 0.927278, 0.948052, 0.950342], atol=0.000001
    )
