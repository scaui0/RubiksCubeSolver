from functools import partial

from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QBrush, QColor, QFont, QCloseEvent, QKeyEvent
from PyQt6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsRectItem, QDialog, QProgressBar, QLabel
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton

from rubiks_cube_solver import new, Color
from .util import cube_cords


COLOR_TO_RGB = {
    Color.RED: (255, 0, 0),
    Color.ORANGE: (255, 165, 0),
    Color.GREEN: (0, 255, 0),
    Color.BLUE: (0, 0, 255),
    Color.YELLOW: (255, 255, 0),
    Color.WHITE: (255, 255, 255),
}


class CubeView(QGraphicsView):
    def __init__(self, parent=None, size=30, cube=new()):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))

        self.cube = cube

        self.rects = []
        for from_, to in cube_cords(size):
            rect = QGraphicsRectItem(*from_, size, size)
            self.scene().addItem(rect)
            self.rects.append(rect)

    def set_color(self, i, r, g, b):
        self.rects[i].setBrush(QBrush(QColor(r, g, b)))

    def set_values(self, colors):
        for i, (r, g, b) in enumerate(colors):
            self.set_color(i, r, g, b)

    def run_move(self, move):
        pass

    def update_colors(self):
        for i, c in enumerate(self.cube):
            self.set_color(i, *COLOR_TO_RGB[c])


class MoveButtons(QWidget):
    button_pressed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.buttons = []
        moves_layout = QVBoxLayout()
        for moves in [(x, x + "'", x + "2") for x in "ULFRBD"]:
            lay = QHBoxLayout()
            for m in moves:
                b = QPushButton(m, pressed=partial(self.button_pressed.emit, m))
                self.buttons.append(b)
                lay.addWidget(b)
            moves_layout.addLayout(lay)

        self.setLayout(moves_layout)


DEV = True


class Dialog(QDialog):
    def closeEvent(self, event: QCloseEvent):
        if not DEV:
            event.ignore()
        else:
            event.accept()


class Progress(Dialog):
    def __init__(self):
        super().__init__()

        self.moves = []

        self.progress = QProgressBar()
        self.label = QLabel()
        self.label.setWordWrap(True)

        layout = QVBoxLayout()
        layout.addWidget(self.progress)
        layout.addWidget(self.label)
        self.setLayout(layout)

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet("QDialog { border: 2px solid black; border-radius: 5px; }")
        self.setModal(True)

    def update_moves(self, index, move=None):
        self.progress.setValue(index + 1)
        label_text = " ".join(
            f"<span style='color: green;'>{m}</span>" if i < index else m
            for i, m in enumerate(self.moves)
        )
        self.label.setText(label_text)
        self.adjustSize()
        # print(f"{index + 1}/{len(self.moves)}", move)

    def exec(self):
        self.progress.setMaximum(len(self.moves))
        self.update_moves(0)
        return super().exec()


class BlockingDialog(Dialog):
    exit_automatic_mode = pyqtSignal()

    def __init__(self, text):
        super().__init__()

        self.label = QLabel(text)
        # self.label.setWordWrap(True)
        font = QFont()
        font.setPointSize(20)
        self.label.setFont(font)

        layout = QVBoxLayout()
        layout.addWidget(self.label)
        self.setLayout(layout)

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setStyleSheet("QDialog { border: 2px solid black; border-radius: 5px; }")
        self.setModal(True)

    def setText(self, text):
        self.label.setText(text)
        self.adjustSize()
        self.show()

    def show(self, text=None):
        super().show()
        if text is not None:
            self.setText(text)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.exit_automatic_mode.emit()
        else:
            super().keyPressEvent(event)
