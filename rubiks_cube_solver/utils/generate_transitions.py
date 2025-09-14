import json
from pathlib import Path

from ..cube import BASE_MOVES
from .. import calc_index
from ..enums import MoveType
from ..parse_json_content import Move, RotateFace


ROTATION_MOVES = (  # y, x
    ((0, 0), (0, 2)),
    ((0, 1), (1, 2)),
    ((0, 2), (2, 2)),
    ((1, 2), (2, 1)),
    ((2, 2), (2, 0)),
    ((2, 1), (1, 0)),
    ((2, 0), (0, 0)),
    ((1, 0), (0, 1)),
    ((1, 1), (1, 1))
)

ROTATION_MOVES_COUNTERCLOCKWISE = tuple(((t1, f1), (t2, f2)) for (f1, t1), (f2, t2) in ROTATION_MOVES)


def generate_transitions(move_parts):
    for sub in move_parts:
        if isinstance(sub, Move):
            r = range(2, -1, -1) if sub.reverse else range(3)
            for f, t in enumerate(r):
                if sub.from_type == MoveType.HORIZONTAL:
                    from_pos = calc_index(sub.from_face.root, sub.from_index, f)
                else:
                    from_pos = calc_index(sub.from_face.root, f, sub.from_index)

                if sub.to_type == MoveType.HORIZONTAL:
                    to_pos = calc_index(sub.to_face.root, sub.to_index, t)
                else:
                    to_pos = calc_index(sub.to_face.root, t, sub.to_index)

                yield from_pos, to_pos

        elif isinstance(sub, RotateFace):
            rotation_moves = ROTATION_MOVES if sub.clockwise else ROTATION_MOVES_COUNTERCLOCKWISE
            for from_cords, to_cords in rotation_moves:
                yield calc_index(sub.face.root, *from_cords), calc_index(sub.face.root, *to_cords)
        else:
            print("Wrong type!")


def generate_full_transitions(moves):
    return {
        "moves": {k: tuple(generate_transitions(v)) for k, v in moves.moves.items()},
        "groups": moves.groups,
        "move_mappings": moves.move_mappings
    }


def main():
    (Path(__file__).parent.parent / "base_move_transitions.json").write_text(
        json.dumps(generate_full_transitions(BASE_MOVES))
    )


if __name__ == '__main__':
    main()
