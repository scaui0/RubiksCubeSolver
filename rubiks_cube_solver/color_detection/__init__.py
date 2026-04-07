import json
from itertools import islice
from pathlib import Path

import numpy as np
import torch
from torch import nn
from tqdm import tqdm

MODEL_PATH_DEFAULT = Path(__file__).parent / "model.pth"
DEVICE = torch.accelerator.current_accelerator().type if torch.accelerator.is_available() else "cpu"

COLOR_TO_INT = {
    "W": 0,
    "O": 1,
    "G": 2,
    "R": 3,
    "B": 4,
    "Y": 5,
}


class ColorModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Flatten(),
            nn.Linear(3 * 54, 512),
            nn.ReLU(),
            nn.Linear(512, 1024),
            nn.ReLU(),
            nn.Linear(1024, 512),
            nn.ReLU(),
            nn.Linear(512, 6 * 54),
        )

    def forward(self, x):
        return self.net(x)


def load_model(model_path):
    model = ColorModel().to(DEVICE)
    model.load_state_dict(torch.load(model_path, weights_only=True))
    return model


class ColorDetection:
    def __init__(self, model_path=None, device=None):
        self.model_path = model_path or MODEL_PATH_DEFAULT
        self.device = device or DEVICE

        self.model = load_model(self.model_path).to(self.device)

    def predict_probabilities(self, colors):
        self.model.eval()
        with torch.no_grad():
            arr = np.array(colors, dtype=np.float32).reshape(1, -1)
            logits = self.model(torch.tensor(arr).to(device=DEVICE) / 255.0)
            return np.squeeze(torch.softmax(logits.view(-1, 54, 6), dim=2).cpu().numpy(), axis=0)

    def predict_colors(self, colors):
        return np.argmax(self.predict_probabilities(colors), axis=1)


def main():
    COLOR_NAMES = ["White", "Orange", "Green", "Red", "Blue", "Yellow"]

    SAMPLES = 100_000

    def print_table(probs):
        header = " | ".join(f"{name:^7}" for name in COLOR_NAMES)
        values = " | ".join(f"{prob:^7.1f}" for prob in probs)

        print(header)
        print(values)

    color_detection = ColorDetection()
    accuracies = np.zeros(shape=(SAMPLES,))

    for i, data in tqdm(
            enumerate(islice(
                json.loads((Path(__file__).parent / "color_samples.json").read_text("utf-8")), SAMPLES
            )),
            total=SAMPLES
    ):
        color_data, output = data
        color_data = tuple(map(tuple, color_data))
        output = tuple(map(COLOR_TO_INT.get, output))

        probs = color_detection.predict_probabilities(color_data)

        predicted_colors = np.argmax(probs, axis=1)
        accuracies[i] = (np.array(output) == predicted_colors).sum()

    accuracy = (accuracies / 54.0).mean() * 100
    print(f"Accuracy: {accuracy} %")


if __name__ == '__main__':
    main()
