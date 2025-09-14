import os
from functools import cache
from pathlib import Path

import numpy as np


os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"
from tensorflow.keras.models import load_model


MODEL_PATH_DEFAULT = Path(__file__).parent / "color_detection_model.keras"


class ColorDetection:
    """Simple AI-based color detection."""

    def __init__(self, model_path=None):
        if model_path is None:
            model_path = MODEL_PATH_DEFAULT

        self.model = load_model(model_path)

    @cache
    def _predict(self, r, g, b):
        return self.model.predict(np.array([[r, g, b]]) / 255.0, verbose=0)

    def predict_color(self, r, g, b):
        return int(np.argmax(self._predict(r, g, b)))

    def predict_colors(self, *colors):
        return tuple(self.predict_color(r, g, b) for r, g, b in colors)

    def predict_color_probabilities(self, r, g, b):
        return [float(p) for p in self._predict(r, g, b)[0]]

    def predict_colors_probabilities(self, *colors):
        return tuple(self.predict_color_probabilities(r, g, b) for r, g, b in colors)


if __name__ == '__main__':
    color_detection = ColorDetection()
    print(color_detection.predict_color_probabilities(87, 43, 28))

    COLOR_NAMES = ["White", "Orange", "Green", "Red", "Blue", "Yellow"]

    probabilities = (color_detection.model.predict(np.array([[87, 43, 28]]) / 255.0)[0] * 100).round(1)

    header = " | ".join(f"{name:^7}" for name in COLOR_NAMES)
    values = " | ".join(f"{prob:^7.1f}" for prob in probabilities)

    print(header)
    print(values)
