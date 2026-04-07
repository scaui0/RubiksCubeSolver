import sys
import traceback
from functools import partial
from typing import Any

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QBrush
from PyQt6.QtWidgets import QApplication, QGraphicsView, QGraphicsScene, QGraphicsRectItem, QWidget, QVBoxLayout, \
    QPushButton, QHBoxLayout, QSpinBox

from . import Color, new, run_move, calc_index, scramble, ALL_MOVES


COLOUR_TO_QT_COLOUR = {
    Color.WHITE: Qt.GlobalColor.white,
    Color.BLUE: Qt.GlobalColor.blue,
    Color.RED: Qt.GlobalColor.red,
    Color.GREEN: Qt.GlobalColor.green,
    Color.YELLOW: Qt.GlobalColor.yellow,
    Color.ORANGE: QColor(255, 165, 0)
}


def handle_exception(exc_type, exc_value, exc_traceback):
    # if issubclass(exc_type, KeyboardInterrupt):
    #     sys.__excepthook__(exc_type, exc_value, exc_traceback)
    #     return

    traceback.print_exception("Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))
    sys.exit()


sys.excepthook = handle_exception


class RubiksCubeView(QGraphicsView):
    def __init__(self, cube):
        super().__init__()
        self.setWindowTitle('Rubik\'s Cube 2D')
        self.setScene(QGraphicsScene(self))

        size = 50

        self.new_rects: list[Any] = [None for _ in range(6 * 9)]

        y = 0
        for indent, face_positions in (
                (3, (0,)),
                (0, (1, 2, 3, 4)),
                (3, (5,))
        ):
            y += 3
            for line in range(3):
                for face_x, face_position in enumerate(face_positions):
                    face = cube[face_position * 9:face_position * 9 + 9]
                    for x, color in enumerate(face[line * 3:line * 3 + 3]):
                        rect = QGraphicsRectItem((x + indent + face_x * 3) * size, (y + line) * size, size, size)
                        rect.setBrush(QBrush(COLOUR_TO_QT_COLOUR[color]))

                        self.new_rects[calc_index(face_position, line, x)] = rect
                        self.scene().addItem(rect)

    def redraw(self, cube):
        for i in range(6 * 9):
            self.new_rects[i].setBrush(QBrush(COLOUR_TO_QT_COLOUR[cube[i]]))


class Window(QWidget):
    def __init__(self, cube):
        super().__init__()
        self.setLayout(QHBoxLayout())
        self.move_layout = QVBoxLayout(self)

        self.cube_view = RubiksCubeView(cube)

        self.current_cube = cube

        self.layout().addWidget(self.cube_view)
        self.layout().addLayout(self.move_layout)

        for move in ALL_MOVES:
            self.move_layout.addWidget(
                QPushButton(move, clicked=partial(self.run_move, move))
            )
        self.move_layout.addStretch()
        self.move_layout.addWidget(QPushButton("Reset", clicked=self.solve_instead))

        self.scramble_num = QSpinBox()
        self.scramble_num.setValue(20)
        self.scramble_num.setMaximum(9999)
        self.move_layout.addWidget(self.scramble_num)
        self.move_layout.addWidget(QPushButton("Scramble", clicked=self.scramble))

    def solve_instead(self):
        self.current_cube = new()
        self.cube_view.redraw(self.current_cube)

    def run_move(self, move):
        self.current_cube = run_move(self.current_cube, move)
        self.cube_view.redraw(self.current_cube)

    def scramble(self):
        self.current_cube = scramble(self.current_cube, self.scramble_num.value())
        self.cube_view.redraw(self.current_cube)


def start_gui():
    app = QApplication([])
    window = Window(new())
    window.show()
    app.exec()


if __name__ == '__main__':
    start_gui()
