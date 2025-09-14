from fastapi import FastAPI, WebSocket
from pydantic import BaseModel, Field, field_validator

from .translate_to_robot_moves import CubeRotation, to_robot_moves, chain
from .. import Color, run_moves
from ..entry_point import EntryPoint
from ..enums import COLOR_FROM_SHORTCODE
from ..gui import get_original_index
from ..indexing import is_cube_valid
from ..utils.move_pruner import prune_moves


ROBOT_CONFIG = {"start_moves_before_scanning": [{"type": "rotate_cube_with_arm", "times": 4}]}
# TODO: transfer the config to the robot for better handling with other robots.
START_COMMANDS = (
    {"type": "start", "config": ROBOT_CONFIG},
    {"type": "wait_for_new_cube"}
)

app = FastAPI()


def prepare_moves(moves, cube_rotation=None):
    if cube_rotation is None:
        cube_rotation = CubeRotation()
    robot_moves = (list(to_robot_moves(moves, cube_rotation, move_arm_down=True))
                   + [[{"type": "rotate_plate", "times": 8}]])  # Be happy about the solution :)
    flat_robot_moves = list(chain(*robot_moves))
    return robot_moves, flat_robot_moves


async def process_command(websocket: WebSocket, command: dict) -> list[list[int]] | None:
    match command:
        case {"type": "scan_cube"}:
            await websocket.send_json(command)
            return (await websocket.receive_json())["colors"]
        case {"type": "run_moves", "moves": moves}:
            robot_moves, flat_robot_moves = prepare_moves(moves)

            await websocket.send_json({"type": "run_moves", "moves": flat_robot_moves})
            while len(robot_moves) != 0:  # if there are robot moves while True
                index = (await websocket.receive_json())["index"]

                move_index = get_original_index(robot_moves, index)
                move_index_next = get_original_index(robot_moves, index + 1)
                is_last_part_of_move = (
                        move_index_next != move_index
                        and move_index < len(moves)
                )

                if is_last_part_of_move:
                    print("|", end="")  # TODO: add progressbar
                await websocket.send_json({})
                if index == len(flat_robot_moves) - 1:  # end of moves reached
                    await websocket.receive_json()
                    print()
                    break

        case {"type": "wait_for_new_cube" | "start"}:
            await websocket.send_json(command)
            await websocket.receive_json()

    return None


@app.websocket("/robot")
async def solve_cube_endpoint(websocket: WebSocket):
    await websocket.accept()
    entry_point = EntryPoint()

    for command in START_COMMANDS:
        await process_command(websocket, command)

    while True:
        colors_raw = await process_command(websocket, {"type": "scan_cube"})
        print("Evaluating colors...")
        colors = tuple(map(Color, entry_point.predict_colors(*colors_raw)))
        print("Solving cube...")
        solution = entry_point.prune(await entry_point.solve_kociemba_async(colors))
        await process_command(websocket, {"type": "run_moves", "moves": solution})
        print("Waiting for new cube...")
        await process_command(websocket, {"type": "wait_for_new_cube"})


class CubeState(BaseModel):
    state: str

    @field_validator("state", mode="after")
    def load_cube_state(cls, data):
        return tuple(map(COLOR_FROM_SHORTCODE.get, data))


class Moves(BaseModel):
    moves: list[str] = Field(max_length=100_000)


@app.post("/solve_cube")
async def solve_cube(cube: CubeState):  # TODO: add check for valid cubes
    entry_point = EntryPoint()
    cube = cube.state
    return await entry_point.solve_kociemba_async(cube)


@app.post("/run_moves")
async def run_moves_post(cube: CubeState, moves: Moves):
    return "".join(c.name[0].lower() for c in run_moves(cube.state, moves.moves))


@app.post("/is_cube_valid")
async def is_cube_valid_post(cube: CubeState):
    return is_cube_valid(cube.state)


@app.post("/prune")
async def prune_post(moves: Moves):
    return prune_moves(moves.moves)
