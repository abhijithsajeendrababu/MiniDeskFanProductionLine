"""Train a Random Forest and evaluate on separate synthetic test images."""

import csv
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from .inspect_image import CLASSES, IMAGE_SIZE, MODEL_PATH, image_features


AI_DIR = Path(__file__).resolve().parent
DATA_DIR = AI_DIR / "data"
REPORT_DIR = AI_DIR / "reports"


def load_split(split):
    features, labels, paths, hashes = [], [], [], set()
    for label in CLASSES:
        files = sorted((DATA_DIR / split / label).glob("*.png"))
        if not files:
            raise ValueError(
                f"No images in {split}/{label}. Run: python -m ai.generate_data"
            )
        for path in files:
            features.append(image_features(path))
            labels.append(label)
            paths.append(path)
            hashes.add(sha256(path.read_bytes()).hexdigest())
    return np.asarray(features), np.asarray(labels), paths, hashes


def main():
    print("Loading training and test images...", flush=True)
    x_train, y_train, _, train_hashes = load_split("train")
    x_test, y_test, test_paths, test_hashes = load_split("test")
    if train_hashes.intersection(test_hashes):
        raise ValueError("An identical image appears in both train and test data.")

    print(f"Training images: {len(y_train)}", flush=True)
    print(f"Test images: {len(y_test)}", flush=True)

    # Fixed settings; test images are never used to fit the model.
    model = RandomForestClassifier(
        n_estimators=250,
        random_state=42,
        n_jobs=-1,
        class_weight="balanced",
    )
    print("Training Random Forest on the CPU...", flush=True)
    model.fit(x_train, y_train)

    train_accuracy = float(accuracy_score(y_train, model.predict(x_train)))
    predictions = model.predict(x_test)
    test_accuracy = float(accuracy_score(y_test, predictions))
    matrix = confusion_matrix(y_test, predictions, labels=list(CLASSES))
    report = classification_report(
        y_test, predictions, labels=list(CLASSES),
        output_dict=True, zero_division=0,
    )
    packages = {
        name: version(name)
        for name in ("scikit-learn", "numpy", "pillow", "joblib")
    }
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model,
            "image_size": IMAGE_SIZE,
            "classes": list(CLASSES),
            "trained_at": timestamp,
            "package_versions": packages,
            "scope": "Synthetic front-view fan drawings only",
        },
        MODEL_PATH,
    )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    metrics = {
        "trained_at": timestamp,
        "train_samples": len(y_train),
        "test_samples": len(y_test),
        "train_accuracy": train_accuracy,
        "test_accuracy": test_accuracy,
        "class_order": list(CLASSES),
        "confusion_matrix": matrix.tolist(),
        "classification_report": report,
        "package_versions": packages,
        "limitation": (
            "Train and test images come from the same synthetic generator. "
            "These results do not demonstrate accuracy on real photographs."
        ),
    }
    (REPORT_DIR / "test_metrics.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    with (REPORT_DIR / "confusion_matrix.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["Actual / Predicted", *CLASSES])
        for label, row in zip(CLASSES, matrix):
            writer.writerow([label, *row.tolist()])

    with (REPORT_DIR / "test_predictions.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["image", "actual", "predicted"])
        for path, actual, predicted in zip(test_paths, y_test, predictions):
            writer.writerow([path.relative_to(AI_DIR).as_posix(), actual, predicted])

    print(f"\nTraining accuracy: {train_accuracy:.1%}")
    print(f"Test accuracy: {test_accuracy:.1%}")
    print("\nTest classification report:")
    print(classification_report(
        y_test, predictions, labels=list(CLASSES), zero_division=0
    ))
    print("Confusion matrix: rows=actual, columns=predicted")
    print("Class order:", ", ".join(CLASSES))
    print(matrix)
    print(f"\nSaved model: {MODEL_PATH}")
    print(f"Saved evaluation reports: {REPORT_DIR}")
    print("Results apply only to this synthetic drawing dataset.")


if __name__ == "__main__":
    main()
