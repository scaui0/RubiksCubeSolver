import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from . import MODEL_PATH_DEFAULT, DEVICE, ColorModel, COLOR_TO_INT


def load_data():
    """Load JSON and return (x: float32 numpy, y: int64 numpy)."""
    path = Path(__file__).parent / "color_samples.json"
    samples = json.loads(path.read_text(encoding="utf-8"))

    # print(np.array(np.array(samples, dtype=object)[:, 0, :], dtype=np.uint8))
    x = np.stack([np.array(s[0], dtype=np.float32) / 255.0 for s in samples])
    y = np.stack([np.array(list(map(COLOR_TO_INT.get, s[1])), dtype=np.uint8) for s in samples])

    return x, y


EPOCHS = 500
BATCH_SIZE = 128
LR = 1e-3


def generate_model():
    x_train, y_train = load_data()

    x_tensor = torch.from_numpy(x_train).to(device=DEVICE)
    y_tensor = torch.from_numpy(y_train).to(device=DEVICE)

    dataset = TensorDataset(x_tensor, y_tensor)
    loader = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=True)

    model = ColorModel().to(DEVICE)
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)
    criterion = nn.CrossEntropyLoss()

    model.train()
    for epoch in range(1, EPOCHS + 1):
        epoch_loss = 0.0
        correct = 0
        total = 0
        for xb, yb in loader:
            optimizer.zero_grad()
            # print(xb)
            yb = yb.view(-1, 54)
            out = model(xb).view(-1, 54, 6)
            loss = criterion(out.view(-1, 6), yb.view(-1))
            loss.backward()
            optimizer.step()

            epoch_loss += loss.item() * xb.size(0)
            pred = out.argmax(dim=2)
            correct += (pred == yb).sum().item()
            total += yb.size(0)

        if epoch % 10 == 0 or epoch == 1:
            print(f"Epoch {epoch}/{EPOCHS} Loss: {epoch_loss / total:.4f} Acc: {correct / total:.4f}")

    torch.save(model.state_dict(), MODEL_PATH_DEFAULT)


if __name__ == "__main__":
    generate_model()
