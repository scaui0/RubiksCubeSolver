import itertools
import json
from pathlib import Path

from fastapi import FastAPI
from starlette.websockets import WebSocket

from rubiks_cube_solver import Color, new, run_moves, random_moves
from rubiks_cube_solver.api.translate_to_robot_moves import CubeRotation, to_robot_moves, move_to_cube_position


app = FastAPI()


config = {"start_moves_before_scanning": [{"type": "rotate_cube_with_arm", "times": 4}]}


@app.websocket("/scan_cube_for_ai_training")
async def scan_cube_for_ai_training(web_socket: WebSocket):
    def save_colors(colors: list[tuple[int, int, int, Color]]):
        result = []
        for cube_colors in colors:
            # for r, g, b, correct in cube_colors:
            #     result.append((r, g, b, correct.name[0]))

            result.append([[r, g, b, correct.name[0]] for r, g, b, correct in cube_colors])

        (Path(__file__).parent.parent / "color_detection/raw_colors.json").write_text(
            json.dumps(result, indent=2), encoding="utf-8"
        )

    await web_socket.accept()
    await web_socket.send_text(json.dumps(config))

    RANDOM_MOVES = False
    ITERATIONS = 100

    cube_rotation = CubeRotation()

    cube = new()
    all_data = []

    for i in range(ITERATIONS):
        received_colors = json.loads(await web_socket.receive_text())

        color_with_correct = tuple((r, g, b, c) for (r, g, b), c in zip(received_colors, cube))
        all_data.append(color_with_correct)

        moves = random_moves(5) if RANDOM_MOVES else ()
        cube = run_moves(cube, moves)

        robot_data = list(to_robot_moves(moves, cube_rotation))

        if i == ITERATIONS - 1:
            await web_socket.close(reason="End of programm")
        else:
            # await web_socket.send_text(json.dumps(
            #     list(itertools.chain(*robot_data)) + move_to_cube_position(cube_rotation, "D", "B"), indent=2)
            # )
            await web_socket.send_text(json.dumps(
                list(itertools.chain(*robot_data)), indent=2)
            )

        print(color_with_correct)
        save_colors(all_data)
