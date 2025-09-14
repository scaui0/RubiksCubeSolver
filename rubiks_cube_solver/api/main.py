import asyncio
import itertools
import json
from pathlib import Path
from traceback import print_exception

from test_gui.widgets import CubeView
import uvicorn
from PyQt6.QtWidgets import QApplication
from fastapi import FastAPI, WebSocket

from .translate_to_robot_moves import to_robot_moves, CubeRotation, move_to_cube_position
from .. import new, run_moves, Color, print_cube, random_moves
from ..entry_point import EntryPoint, CorrectionAlgorithm
from ..indexing import is_cube_valid


app = FastAPI()


config = {"start_moves_before_scanning": [{"type": "rotate_cube_with_arm", "times": 4}]}


@app.websocket("/scan_cube_for_ai_training")
async def scan_cube_for_ai_training(web_socket: WebSocket):
    def save_colors(colors: list[tuple[int, int, int, Color]]):
        result = []
        for r, g, b, correct in colors:
            result.append((r, g, b, correct.name[0]))

        (Path(__file__).parent.parent / "color_detection/colors.db.json").write_text(
            json.dumps(result, indent=2), encoding="utf-8"
        )

    await web_socket.accept()
    await web_socket.send_text(json.dumps(config))

    RANDOM_MOVES = False
    ITERATIONS = 100

    cube_rotation = CubeRotation()

    cube = new()  # 0=Rot, 1=Orange, 2=Gelb, 3=Weiß, 4=Blau, 5=Grün
    cube = run_moves(cube, ("R", "U'", "F2", "L", "B"))
    all_data = []

    for i in range(ITERATIONS):
        colors = json.loads(await web_socket.receive_text())
        print(f"Colors: {colors}")

        color_with_correct = tuple((r, g, b, c) for (r, g, b), c in zip(colors, cube))
        all_data.extend(color_with_correct)

        moves = random_moves(5) if RANDOM_MOVES else ()
        # moves = ()
        cube = run_moves(cube, moves)

        robot_data = list(to_robot_moves(moves, cube_rotation))

        if i == ITERATIONS - 1:
            await web_socket.close(reason="End of programm")
        else:
            await web_socket.send_text(json.dumps(
                list(itertools.chain(*robot_data)) + move_to_cube_position(cube_rotation, "D", "B"), indent=2)
            )

        print(all_data)
        save_colors(all_data)


a = QApplication([""])


@app.websocket("/solve_cube")
async def solve_cube(web_socket: WebSocket):
    await web_socket.accept()
    await web_socket.send_text(json.dumps(config))

    cube_rotation = CubeRotation()

    entry_point = EntryPoint()

    while True:
        colors_raw = await web_socket.receive_text()
        colors = json.loads(colors_raw)

        c = CubeView()
        c.set_values(colors)
        c.show()
        a.exec()

        cube = tuple(Color(p) for p in entry_point.predict_colors(*colors))

        print_cube(cube)

        if not is_cube_valid(cube):
            try:
                cube = tuple(Color(x) for x in entry_point.correct_colors(colors, CorrectionAlgorithm.NEW))
                print("Corrected!" if is_cube_valid(cube) else "Correction failed!")
                print_cube(cube)
            except ValueError as e:
                print_exception(e)

        if not is_cube_valid(cube):
            await web_socket.send_json({"status": "failed", "retry": True})
        else:
            print("Calculating...")

            # solution = entry_point.prune(await entry_point.solve_kociemba_async(cube))
            solution = await asyncio.to_thread(entry_point.solve, cube)
            # solution = entry_point.prune(await asyncio.to_thread(entry_point.solve_kociemba_async, cube))

            print(f"Solution: {solution}")

            robot_data = list(to_robot_moves(solution, cube_rotation))
            await web_socket.send_json(
                {"status": "passed", "robot": list(itertools.chain(*robot_data)), "moves": solution}
            )


def main():
    uvicorn.run(app, host="192.168.137.1", port=3456)
