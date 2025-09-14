import httpx
import requests

from rubiks_cube_solver import calc_index


class CubeSolveFailed(Exception):
    pass


def cube_to_api_cube(cube: list[int]) -> str:
    # The colors at the centers
    up = cube[calc_index(0, 1, 1)]
    left = cube[calc_index(1, 1, 1)]
    front = cube[calc_index(2, 1, 1)]
    right = cube[calc_index(3, 1, 1)]
    back = cube[calc_index(4, 1, 1)]
    down = cube[calc_index(5, 1, 1)]

    names = {
        up: "u",
        left: "l",
        front: "f",
        right: "r",
        back: "b",
        down: "d",
    }

    faces = (0, 3, 2, 5, 1, 4)

    new_cube = [
        names[cube[calc_index(f, row, col)]]
        for f in faces
        for row in range(3)
        for col in range(3)
    ]
    return "".join(new_cube)


def process_response(response: str):
    text = response.splitlines()[1]
    if text == "Cube cannot be solved. Missing or wrong facelet colors!":
        raise CubeSolveFailed(text)
    return text.split()


def solve_kociemba(cube):
    cube = cube_to_api_cube(cube)
    return process_response(requests.get(
        "http://localhost:8081",
        params=cube
    ).text)


async def solve_kociemba_async(cube: list[int] | str):
    cube = cube_to_api_cube(cube)
    async with httpx.AsyncClient() as client:
        return process_response((await client.get("http://localhost:8081", params=cube)).text)
