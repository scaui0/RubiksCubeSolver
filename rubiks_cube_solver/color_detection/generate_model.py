import json
from itertools import chain
from pathlib import Path

import numpy as np
# from matplotlib import pyplot as plt
from tensorflow.keras.callbacks import EarlyStopping
from tensorflow.keras.layers import Dense, Input
from tensorflow.keras.models import Sequential
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.utils import to_categorical

from . import MODEL_PATH_DEFAULT


COLOR_TO_INT = {
    "W": 0,
    "O": 1,
    "G": 2,
    "R": 3,
    "B": 4,
    "Y": 5
}


def load_data():
    raw = json.loads((Path(__file__).parent / "colors.db.json").read_text("utf-8"))
    raw = list((chain(raw)))

    data = np.array(raw)
    return (data[:, :-1].astype(float) / 255.0,
            to_categorical(np.vectorize(COLOR_TO_INT.get)(data[:, -1]), num_classes=6))


def show_diagramm(history):
    loss = history.history['loss']
    accuracy = history.history['accuracy']
    epochs = range(1, len(loss) + 1)

    plt.figure(figsize=(10, 4))

    # Loss-Diagramm
    plt.subplot(1, 2, 1)
    plt.plot(epochs, loss, label='Training Loss', marker='o')
    plt.xlabel('Epochs')
    plt.ylabel('Loss')
    plt.title('Loss während des Trainings')
    plt.legend()

    # Genauigkeits-Diagramm
    plt.subplot(1, 2, 2)
    plt.plot(epochs, accuracy, label='Training Accuracy', marker='o')
    plt.xlabel('Epochs')
    plt.ylabel('Accuracy')
    plt.title('Genauigkeit während des Trainings')
    plt.legend()

    plt.tight_layout()
    plt.show()


EPOCHS = 100
EPOCHS = 500
BATCH_SIZE = 128


def generate_model():
    x_train, y_train = load_data()

    model = Sequential([
        Input((3,)),
        Dense(32, activation="relu"),
        Dense(64, activation="relu"),
        Dense(16, activation="relu"),
        Dense(6, activation="softmax")
    ])

    model.compile(
        optimizer="adam",  # Adam(learning_rate=0.0001)
        loss="categorical_crossentropy",
        metrics=["accuracy"]
    )

    history = model.fit(x_train, y_train, epochs=EPOCHS, batch_size=BATCH_SIZE,)
    model.save(MODEL_PATH_DEFAULT)
    # show_diagramm(history)


if __name__ == '__main__':
    generate_model()
