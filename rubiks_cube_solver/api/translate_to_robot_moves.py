# Faces are:
# L - Left, F - Front, R - Right, U - Up, B - Back, D - Down


def chain(*iterables):
    for i in iterables:
        yield from i


MOVE_TO_DOUBLE_MOVE = {
    "E": ("D", "U'"),
    "E'": ("D'", "U"),
    "E2": ("D2", "U2"),
    "M": ("L", "R'"),
    "M'": ("L'", "R"),
    "M2": ("L2", "R2"),
    "S": ("F", "B'"),
    "S'": ("F'", "B"),
    "S2": ("F2", "B2")
}


def split_move(move) -> tuple[tuple[str, int], ...]:
    if move in MOVE_TO_DOUBLE_MOVE:
        return tuple(split_move(m)[0] for m in MOVE_TO_DOUBLE_MOVE[move])

    elif len(move) == 1:  # No suffix
        return (move, -1),
    elif move[1] == "'":
        return (move[0], 1),
    elif move[1] == "2":
        return (move[0], 2),
    raise ValueError(f"Invalid move: {move}")


CUBE_ROTATIONS = {
    "Z": {0: 1, 1: 5, 5: 3, 3: 0, 2: 2, 4: 4},
    "Z'": {1: 0, 0: 3, 3: 5, 5: 1, 2: 2, 4: 4},
    "Z2": {0: 5, 5: 0, 1: 3, 3: 1, 2: 2, 4: 4},

    "Y": {1: 2, 2: 3, 3: 4, 4: 1, 0: 0, 5: 5},
    "Y'": {4: 3, 3: 2, 2: 1, 1: 4, 0: 0, 5: 5},
    "Y2": {1: 3, 3: 1, 2: 4, 4: 1, 0: 0, 5: 5},

    "X": {0: 2, 1: 1, 2: 5, 3: 3, 4: 0, 5: 4},
    "X'": {0: 4, 1: 1, 2: 0, 3: 3, 4: 5, 5: 2},
    "X2": {0: 5, 1: 1, 2: 4, 3: 3, 4: 2, 5: 0},

    # "S": {0: 4, 1: 0, 2: 3, 3: 5, 4: 1, 5: 2},  # X', Y
    # "S'": {0: 2, 1: 0, 2: 1, 3: 5, 4: 3, 5: 4},  # X, Y'
    # "N": {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 5}  # stay
}


class CubeRotation:
    """Represents the rotation of the hole cube"""

    def __init__(self, state=None):
        if state is None:
            state = ["U", "L", "F", "R", "B", "D"]

        self.state = state

    def rotate(self, moves):
        """
        Rotates the cube

        `moves` can be an iterable (list or tuple) of moves or list a single move as a string.
        """
        if isinstance(moves, (list, tuple)):
            for move in moves:
                self.rotate(move)
        else:
            self.state = [self.state[CUBE_ROTATIONS[moves][i]] for i in range(6)]


def face_move(faces, move):
    return tuple(faces[CUBE_ROTATIONS[move][pos]] for pos in range(6))


POSITION_TO_MOVE = {
    0: "Z2",
    1: "Z'",
    2: ("X'", "Y"),
    3: "Z",
    4: ("X", "Y'"),
    5: ()
}

FACE_DOWN_MOVES = (
    ({"type": "rotate_cube_with_arm", "times": 2, "end": 90},),
    ({"type": "rotate_cube_with_arm", "times": 1, "end": 90},),
    (
        {"type": "arm_down"},
        {"type": "rotate_plate", "times": 1},
        {"type": "rotate_cube_with_arm", "times": 1, "end": 90}
    ),
    ({"type": "rotate_cube_with_arm", "times": 3, "end": 90},),
    (
        {"type": "arm_down"},
        {"type": "rotate_plate", "times": -1},
        {"type": "rotate_cube_with_arm", "times": 1, "end": 90},
    ),
    ({"type": "arm_up"},)
)


def move_to_cube_position(cube_rotation: CubeRotation, face_downside, face_backside=None):
    robot_moves = list(FACE_DOWN_MOVES[cube_rotation.state.index(face_downside)])
    cube_rotation.rotate(POSITION_TO_MOVE[cube_rotation.state.index(face_downside)])

    if face_backside is not None:
        rotations_for_correct_back_face = {  # Simplify some values, e.g. 3 --> -1 and 4 --> 0
            0: 0, 1: 1, 2: 2, 3: -1, 4: 0
        }[cube_rotation.state[1:5].index(face_backside) + 1]

        cube_rotation.rotate(
            ["Y" if rotations_for_correct_back_face > 0 else "Y'"] * abs(rotations_for_correct_back_face)
        )
        if rotations_for_correct_back_face != 0:
            robot_moves.extend(
                ({"type": "arm_down"}, {"type": "rotate_plate", "times": rotations_for_correct_back_face}))

    return robot_moves


def to_robot_moves(moves, cube_rotation, move_arm_down=False):
    # Positions: 0 - Top, 1 - Left, 2 - Front, 3 - Right, 4 - Back, 5 - Bottom
    for face, rotations in chain(*(split_move(x) for x in moves)):
        yield move_to_cube_position(cube_rotation, face) + [{"type": "rotate_plate", "times": rotations}]

    if move_arm_down:
        yield [{"type": "arm_down"}]


def replace_slice_moves(moves):
    """Replace the slice moves `E`, `M` and `S` with their corresponding face turns."""
    for move in moves:
        if move[0] in "EMS":
            yield from MOVE_TO_DOUBLE_MOVE[move]
        else:
            yield move
