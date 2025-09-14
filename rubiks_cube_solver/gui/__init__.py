"""
The implementation of the server-side API with the GUI.

Future improvements:
* Add text for `waiting for new cube`. This would require changing like everything.
* Send colors directly after scan to the server. This would require changing everything too, but it would be
  significantly faster.

"""
import asyncio
import signal
import sys
import traceback
from enum import Enum
from itertools import chain
from logging import getLogger
from pathlib import Path
from queue import Queue, Empty

# noinspection PyUnresolvedReferences
from .._preload_tensorflow import tensorflow  # This line has to be executed before PyQt is imported!
import starlette.websockets
import uvicorn
from PyQt6 import uic
from PyQt6.QtCore import pyqtSignal, QObject, QThread, Qt, QTimer
from PyQt6.QtWidgets import QApplication, QMainWindow
from fastapi import FastAPI, WebSocket

from rubiks_cube_solver import run_move, Color, print_cube
from rubiks_cube_solver.api.translate_to_robot_moves import to_robot_moves, CubeRotation, replace_slice_moves
from rubiks_cube_solver.entry_point import EntryPoint as BaseEntryPoint, SolvingAlgorithm, CorrectionAlgorithm
from rubiks_cube_solver.indexing import is_cube_valid
from .widgets import Progress, BlockingDialog


def setup_close_signals():
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    def handle_exception(exc_type, exc_value, exc_traceback):
        traceback.print_exception(exc_type, exc_value, exc_traceback)
        sys.exit()

    sys.excepthook = handle_exception


setup_close_signals()

logger = getLogger(__name__)
logger.info("Started")


def get_original_index(nested_list, flat_index):
    count = 0
    for i, sublist in enumerate(nested_list):
        if count + len(sublist) > flat_index:
            return i
        count += len(sublist)
    return count


ROBOT_CONFIG = {"start_moves_before_scanning": [{"type": "rotate_cube_with_arm", "times": 4}]}
START_COMMANDS = (
    {"type": "start", "config": ROBOT_CONFIG},
    {"type": "wait_for_new_cube"}
)


class Mode(Enum):
    AUTOMATIC = 0
    MANUAL = 1


class Texts:
    SCANNING = "Scanning cube..."
    SOLVING = "Solving cube..."
    SOLVING_USING_ALGORITHM = "Solving cube using {} algorithm..."
    EVALUATING = "Evaluating colors..."


# TODO: Add enum for commands? Or something equal? Like a funktion command_start(config) or Commands.start?
#  In this case they should return the formatted command as a dict.


async def iterate_queue(queue: Queue, interval: float = 0.2):
    """Non-blocking iterator over a Queue"""
    while True:
        try:
            item = queue.get_nowait()
        except Empty:
            await asyncio.sleep(interval)
        else:
            if item is None:
                return
            yield item


class BaseWorker(QObject):
    finished = pyqtSignal()

    def run(self):
        pass


HOST = "192.168.137.1"
PORT = 3457
USE_LOCALHOST = False
if USE_LOCALHOST:
    HOST = "localhost"


class APIServer(BaseWorker):
    colors_received = pyqtSignal(object)
    run_move = pyqtSignal(int, str)  # index, move
    run_move_done = pyqtSignal()

    def __init__(self, host, port):
        super().__init__()
        self.host = host
        self.port = port
        self.commands = Queue()
        self.add_commands(START_COMMANDS)

        self.app = FastAPI()
        self.app.websocket("/robot")(self.websocket_endpoint)

    async def websocket_endpoint(self, websocket: WebSocket):
        await websocket.accept()
        try:
            async for command in iterate_queue(self.commands):
                logger.info(command)
                match command:
                    case {"type": "run_moves", "moves": moves}:
                        cube_rotation = CubeRotation()

                        robot_moves = (list(to_robot_moves(moves, cube_rotation, move_arm_down=True))
                                       + [[{"type": "rotate_plate", "times": 8}]])
                        flat_robot_moves = list(chain(*robot_moves))

                        await websocket.send_json({"type": "run_moves", "moves": flat_robot_moves})
                        while len(robot_moves) != 0:  # while True if there are robot moves
                            response = await websocket.receive_json()
                            index = response["index"]

                            move_index = get_original_index(robot_moves, index)
                            move_index_next = get_original_index(robot_moves, index + 1)
                            is_last_part_of_move = (
                                    move_index_next != move_index
                                    and move_index < len(moves)
                            )

                            if is_last_part_of_move:
                                self.run_move.emit(
                                    move_index,
                                    moves[move_index]
                                )
                            await websocket.send_json({})
                            if index == len(flat_robot_moves) - 1:  # end of moves reached
                                self.run_move_done.emit()
                                await websocket.receive_json()
                                break
                    case {"type": "scan_cube"}:
                        await websocket.send_json(command)
                        self.colors_received.emit((await websocket.receive_json())["colors"])
                    case {"type": "wait_for_new_cube" | "start"}:
                        await websocket.send_json(command)
                        await websocket.receive_json()


        except starlette.websockets.WebSocketDisconnect:
            pass

    def add_command(self, command):
        self.commands.put(command)

    def add_commands(self, commands):
        for command in commands:
            self.add_command(command)

    def run(self):
        config = uvicorn.Config(
            self.app, self.host, self.port, log_level="info",
            ws_ping_timeout=None, ws_ping_interval=None  # Disable ping
        )
        server = uvicorn.Server(config)
        asyncio.run(server.serve())
        self.finished.emit()


class EntryPoint(BaseWorker):
    solving_state_changed = pyqtSignal(str)
    solved_cube = pyqtSignal(object, bool)
    predicted_cube = pyqtSignal(bool, object)  # if it was successful, the cube

    def __init__(self):
        super().__init__()
        self._base = BaseEntryPoint()
        self.algorithm = SolvingAlgorithm.KOCIEMBA
        self.correcting_algorithm = CorrectionAlgorithm.NEW

    def predict_colors(self, *colors) -> tuple[bool, tuple]:
        cube = tuple(map(Color, self._base.predict_colors(*colors)))
        if is_cube_valid(cube):
            return True, cube
        print_cube(cube)

        try:
            cube = tuple(map(Color, self._base.correct_colors(colors, self.correcting_algorithm)))
        except ValueError:
            return False, cube

        return is_cube_valid(cube), cube

    def solve(self, cube, send_to_api):
        self.solving_state_changed.emit(Texts.SOLVING_USING_ALGORITHM.format(self.algorithm.name.lower()))
        self.solved_cube.emit(self._base.prune(self._base.solve(cube, self.algorithm)), send_to_api)

    def predict_and_solve(self, colors, solve_cube):
        self.solving_state_changed.emit(Texts.EVALUATING)

        was_successful, cube = self.predict_colors(*colors)
        self.predicted_cube.emit(was_successful, cube)
        if was_successful and solve_cube:
            self.solve(cube, solve_cube)
            # The cube should only be solved when in automatic mode. In this case, the moves should be sent to the
            # server.


class ThreadManager:
    def __init__(self, worker):
        """
        Manager to manage Threads and Workers.

        Args:
            worker (QObject): The worker. Has to implement a `run` method.
        """
        self.thread = QThread()
        self.worker = worker
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)

    def start(self):
        self.thread.start()

    def stop(self):
        self.thread.quit()

    def __getattr__(self, name):
        return getattr(self.worker, name)


class MainWindow(QMainWindow):
    cube_received = pyqtSignal(object, bool)
    # list[list[int, int, int]], bool: Cube and if the cube should be solved (automatic mode only)
    solve_cube = pyqtSignal(object, bool)  # cube, send_to_api

    def __init__(self, host=HOST, port=PORT, automatic_mode=False, screen=None):
        super().__init__()

        self.api = ThreadManager(APIServer(host, port))
        self.api.colors_received.connect(self.colors_received)
        self.api.run_move.connect(self.current_move_index_changed)
        self.api.run_move_done.connect(self.running_move_done)

        self.entry_point = ThreadManager(EntryPoint())
        self.cube_received.connect(self.entry_point.predict_and_solve)
        self.solve_cube.connect(self.entry_point.solve)
        self.entry_point.solved_cube.connect(self.run_moves)
        self.entry_point.predicted_cube.connect(self.handle_predicted_cube)

        uic.loadUi(Path(__file__).parent / "main.ui", self)
        self.send_button.clicked.connect(self.send_pressed)
        self.scan_button.clicked.connect(self.scan_clicked)

        self.run_move_dialog = Progress()
        self.run_move_dialog.hide()
        self.api.run_move.connect(self.run_move_dialog.update_moves)
        self.api.run_move_done.connect(self.run_move_dialog.hide)

        self.blocking_dialog = BlockingDialog(Texts.EVALUATING)

        if screen is not None:
            screen_width = screen.geometry().width()
            screen_height = screen.geometry().height()
            self.blocking_dialog.setGeometry(
                screen_width // 2,
                screen_height // 2,
                self.geometry().width(),
                self.geometry().height()
            )

        self.blocking_dialog.exit_automatic_mode.connect(self.exit_automatic_mode)
        self.entry_point.solving_state_changed.connect(self.blocking_dialog.setText)
        self.entry_point.solved_cube.connect(self.blocking_dialog.hide)

        self.prediction_failed_label.setVisible(False)
        self.manual_solve.clicked.connect(self.solve_clicked)
        self.automatic_mode.setChecked(automatic_mode)
        self.automatic_mode.checkStateChanged.connect(self.change_mode)

        self.move_len = 0
        self.mode = Mode.AUTOMATIC if automatic_mode else Mode.MANUAL

        self.api.start()
        self.entry_point.start()

        if automatic_mode:
            QTimer.singleShot(1000, self.scan_clicked)

    def exit_automatic_mode(self):
        self.mode = Mode.MANUAL
        logger.info("Exited automatic mode!")

    def send_pressed(self):
        self.run_moves(self.moves.text().split(), True)

    def run_moves(self, moves, send_to_api=False):
        if not send_to_api:
            self.moves.setText(" ".join(moves))
        else:
            moves = list(replace_slice_moves(moves))
            self.api.add_command({"type": "run_moves", "moves": moves})
            self.run_move_dialog.moves = moves
            self.run_move_dialog.exec()

    def scan_clicked(self):
        self.api.add_command({"type": "scan_cube"})
        self.blocking_dialog.setText(Texts.SCANNING)
        self.blocking_dialog.exec()

    def change_mode(self, current):
        if current == Qt.CheckState.Unchecked:
            self.mode = Mode.MANUAL
        elif current == Qt.CheckState.Checked:
            self.mode = Mode.AUTOMATIC
        else:
            assert False

    def colors_received(self, colors):
        self.cube_view_raw.set_values(colors)
        self.cube_received.emit(colors, self.mode == Mode.AUTOMATIC)

    def set_cube(self, cube):
        self.cube_view.cube = cube
        self.cube_view.update_colors()

    def current_move_index_changed(self, index, move):
        self.cube_view.cube = run_move(self.cube_view.cube, move)
        self.cube_view.update_colors()

    def running_move_done(self):
        if self.mode == Mode.AUTOMATIC:
            self.blocking_dialog.show(Texts.SCANNING)
            self.api.add_commands([{"type": "wait_for_new_cube"}, {"type": "scan_cube"}])

    def solve_clicked(self):
        self.blocking_dialog.show()
        self.solve_cube.emit(self.cube_view.cube, False)  # solve the cube and display the solution

    def handle_predicted_cube(self, was_successful, cube):
        self.set_cube(cube)
        self.blocking_dialog.hide()
        if not was_successful:
            logger.error("Prediction failed")

        self.prediction_failed_label.setVisible(not was_successful)
        if not was_successful and self.mode == Mode.AUTOMATIC:
            self.blocking_dialog.show(Texts.SCANNING)
            self.api.add_command({"type": "scan_cube"})
            logger.info("Rescan because of automatic mode!")
        else:
            self.blocking_dialog.hide()

    def __getattr__(self, item):
        return super().__getattr__(item)


def main(
        screen=-1,  # The last screen available.
        fullscreen=True,
        automatic_mode=False,
        host=HOST,
        port=PORT
):
    """Start the GUI with its API."""
    app = QApplication(sys.argv)
    window = MainWindow(host, port, automatic_mode)

    screens = app.screens()
    if len(screens) != 0 and fullscreen:
        window.setGeometry(screens[screen].geometry())

    window.show()
    app.exec()


if __name__ == '__main__':
    main()
