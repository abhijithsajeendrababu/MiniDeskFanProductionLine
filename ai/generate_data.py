"""Generate synthetic fan images for training and testing."""

import math
from pathlib import Path
import random

from PIL import Image, ImageDraw


DATA_DIR = Path(__file__).resolve().parent / "data"
CLASSES = ("normal", "missing_blade", "missing_guard")
IMAGE_SIZE = 128


def rotate_point(x, y, angle, cx, cy):
    radians = math.radians(angle)
    return (
        cx + x * math.cos(radians) - y * math.sin(radians),
        cy + x * math.sin(radians) + y * math.cos(radians),
    )


def draw_fan(label, rng):
    background = tuple(rng.randint(220, 250) for _ in range(3))
    body = tuple(rng.randint(35, 100) for _ in range(3))
    blade_colour = tuple(rng.randint(70, 170) for _ in range(3))
    guard_colour = tuple(rng.randint(25, 65) for _ in range(3))

    image = Image.new("RGB", (IMAGE_SIZE, IMAGE_SIZE), background)
    draw = ImageDraw.Draw(image)

    cx = rng.randint(59, 69)
    cy = rng.randint(45, 54)
    radius = rng.randint(32, 38)

    # Stand and base.
    draw.rectangle(
        (cx - 5, cy + radius - 5, cx + 5, 108),
        fill=body,
    )
    draw.rounded_rectangle(
        (cx - 25, 105, cx + 25, 117),
        radius=5,
        fill=body,
    )

    # Three broad blades, with a small variation in orientation.
    rotation = rng.uniform(-20, 20)
    missing_index = rng.randrange(3)
    blade_shape = (
        (4, -4),
        (radius * 0.65, -radius * 0.40),
        (radius * 0.90, -radius * 0.12),
        (radius * 0.75, radius * 0.22),
        (5, 5),
    )

    for index in range(3):
        if label == "missing_blade" and index == missing_index:
            continue

        angle = rotation + index * 120
        polygon = [
            rotate_point(x, y, angle, cx, cy)
            for x, y in blade_shape
        ]
        draw.polygon(polygon, fill=blade_colour)

    # Protective guard: outer rings and thin spokes.
    if label != "missing_guard":
        for ring_radius in (radius, radius - 5):
            draw.ellipse(
                (
                    cx - ring_radius,
                    cy - ring_radius,
                    cx + ring_radius,
                    cy + ring_radius,
                ),
                outline=guard_colour,
                width=2,
            )

        for angle in range(0, 360, 30):
            endpoint = rotate_point(radius, 0, angle, cx, cy)
            draw.line((cx, cy, *endpoint), fill=guard_colour, width=1)

    # Motor hub is present in every class.
    draw.ellipse(
        (cx - 7, cy - 7, cx + 7, cy + 7),
        fill=body,
    )

    return image


def generate_split(split, count, seed):
    rng = random.Random(seed)

    for label in CLASSES:
        folder = DATA_DIR / split / label
        folder.mkdir(parents=True, exist_ok=True)

        for index in range(count):
            image = draw_fan(label, rng)
            image.save(folder / f"{index:04d}.png")

        print(f"{split}/{label}: {count} images")


def main():
    # Separate random sequences for training and test images.
    generate_split("train", count=300, seed=2026)
    generate_split("test", count=90, seed=2027)

    print("\nGenerated 900 training images and 270 test images.")
    print(f"Location: {DATA_DIR}")
    print("These are synthetic drawings, not real fan photographs.")


if __name__ == "__main__":
    main()
