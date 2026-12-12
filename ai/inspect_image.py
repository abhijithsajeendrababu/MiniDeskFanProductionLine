"""Shared image preprocessing and inspection of synthetic fan drawings."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from PIL import Image, ImageOps


IMAGE_SIZE = 48
CLASSES = ("normal", "missing_blade", "missing_guard")
MODEL_PATH = Path(__file__).resolve().parent / "models" / "fan_classifier.joblib"


def image_features(path, size=IMAGE_SIZE):
    """Use exactly the same preprocessing for training and inspection."""
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert("RGBA")
        background = Image.new("RGBA", image.size, "white")
        image = Image.alpha_composite(background, image).convert("L")
        image = image.resize((size, size), Image.Resampling.LANCZOS)
        return np.asarray(image, dtype=np.float32).reshape(-1) / 255.0


class FanInspector:
    def __init__(self):
        if not MODEL_PATH.is_file():
            raise FileNotFoundError(
                "No trained model found. Run: python -m ai.train"
            )
        # Load only the model generated locally by our own training script.
        bundle = joblib.load(MODEL_PATH)
        self.model = bundle["model"]
        self.image_size = bundle["image_size"]

    def predict(self, path):
        features = image_features(path, self.image_size)
        scores = self.model.predict_proba([features])[0]
        winner = int(np.argmax(scores))
        return {
            "label": str(self.model.classes_[winner]),
            "score": float(scores[winner]),
            "class_scores": {
                str(label): float(score)
                for label, score in zip(self.model.classes_, scores)
            },
            "scope": "Synthetic fan drawings only",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="Path to a fan drawing")
    args = parser.parse_args()
    try:
        result = FanInspector().predict(args.image)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    print("The score is a model output, not a guarantee of correctness.")


if __name__ == "__main__":
    main()
