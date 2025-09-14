import json
import random
from collections import defaultdict
from pathlib import Path

from .enums import Color, COLOR_FROM_SHORTCODE
from .parse_json_content import Moves


BASE_MOVES = Moves.model_validate_json((Path(__file__).parent / "base_moves.json").read_text(encoding="utf-8"))


def calc_index(face, y, x):
    return face * 9 + y * 3 + x


def load_transitions_from_json(s):
    loaded = json.loads(s)
    return {
        "moves": {n: tuple((f, t) for f, t in m) for n, m in loaded["moves"].items()},
        "groups": loaded["groups"],
        "move_mappings": loaded["move_mappings"]
    }


MOVES = load_transitions_from_json((Path(__file__).parent / "base_move_transitions.json").read_text("utf-8"))
TRANSITIONS = {m: {s[1]: s[0] for s in v} for m, v in MOVES["moves"].items()}  # to, from

for k in TRANSITIONS:
    b = {i: i for i in range(54)}
    b.update(TRANSITIONS[k])
    TRANSITIONS[k] = b


def new():
    return tuple(Color(color) for color in range(6) for _ in range(9))


SOLVED_CUBE = new()


def run_move(cube, move_name):
    mapping = TRANSITIONS.get(move_name, {})
    return tuple(cube[mapping[pos]] for pos in range(len(cube)))


def run_moves(cube, moves):
    new_cube = cube
    for move in moves:
        new_cube = run_move(new_cube, move)
    return new_cube


MOVE_GROUPS = MOVES["groups"]
ALL_MOVES = MOVE_GROUPS["all_moves"]
FACE_MOVES = MOVE_GROUPS["face_moves"]
EMPTY_MOVES = MOVE_GROUPS["empty_moves"]

MOVE_TO_OPPOSITE = defaultdict(lambda: None, MOVES["move_mappings"]["opposite"])


def random_moves(count=100, move_names=None):
    if move_names is None:
        move_names = ALL_MOVES
    return random.choices(move_names, k=count)


def scramble(cube, count=100, move_names=None):
    return run_moves(cube, random_moves(count, move_names))


def is_solved(cube):
    # Just checks whether the cubies on each face are the same. When just moving predefined moves, it should work well.
    for face in range(6):
        colors = [cube[face * 9 + i] for i in range(9)]
        if not all(x == colors[0] for x in colors):
            return False

    return True


def are_corners_solved(cube):
    # Just checks whether the corner-cubies on each face are the same. When just moving predefined moves, it should
    #  work well.
    for face in range(6):
        colors = [cube[face * 9 + i] for i in (0, 2, 6, 8, 4)]
        if not all(x == colors[0] for x in colors):
            return False

    return True


CORNERS_RAW = (  # format face (0-5), row (0-2), column (0, 2)
    ((0, 0, 0), (1, 0, 0), (4, 0, 2)),  # ULB
    ((0, 0, 2), (4, 0, 0), (3, 0, 2)),  # URB
    ((0, 2, 2), (3, 0, 0), (2, 0, 2)),  # URF
    ((0, 2, 0), (2, 0, 0), (1, 0, 2)),  # ULF

    ((5, 0, 0), (1, 2, 2), (2, 2, 0)),  # DLF
    ((5, 2, 0), (4, 2, 2), (1, 2, 0)),  # DLB
    ((5, 2, 2), (3, 2, 2), (4, 2, 0)),  # DRB
    ((5, 0, 2), (2, 2, 2), (3, 2, 0))  # DRF
)

CORNERS = tuple(
    tuple(calc_index(f, r, c) for f, r, c in positions)
    for positions in CORNERS_RAW
)
SOLVED_CORNERS = [([SOLVED_CUBE[x] for x in line], {SOLVED_CUBE[x] for x in line}) for line in CORNERS]

EDGES_RAW = (
    ((0, 0, 1), (4, 0, 1)),  # UB
    ((0, 1, 2), (3, 0, 1)),  # UR
    ((0, 2, 1), (2, 0, 1)),  # UF
    ((0, 1, 0), (1, 0, 1)),  # UL

    ((2, 1, 2), (3, 1, 0)),  # FR
    ((2, 1, 0), (1, 1, 2)),  # FL
    ((4, 1, 2), (1, 1, 0)),  # BL
    ((4, 1, 0), (3, 1, 2)),  # BR

    ((5, 0, 1), (2, 2, 1)),  # DF
    ((5, 1, 0), (1, 2, 1)),  # DL
    ((5, 2, 1), (4, 2, 1)),  # DB
    ((5, 1, 2), (3, 2, 1))  # DR
)

EDGES = tuple(
    tuple(calc_index(f, r, c) for f, r, c, in positions)
    for positions in EDGES_RAW
)
SOLVED_EDGES = [[SOLVED_CUBE[x] for x in line] for line in EDGES]


def print_cube_faces(*faces, prefix="", suffix=""):
    for line in range(3):
        for face in faces:
            print(prefix, end="")
            for c in face[line * 3:line * 3 + 3]:
                print(repr(c), end="  ")
            print(suffix, end="")
        print()


def print_cube(cube):
    print_cube_faces(cube[0:9], prefix=" " * 9)
    print_cube_faces(*(cube[i * 9:(i + 1) * 9] for i in range(1, 5)))
    print_cube_faces(cube[-9:], prefix=" " * 9)


def cube_from_cube_string(cube_string):
    return tuple(map(COLOR_FROM_SHORTCODE.get, cube_string))
