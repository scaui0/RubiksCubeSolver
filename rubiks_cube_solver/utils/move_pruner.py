OPPOSITE_FACES = {"F": "B", "B": "F", "U": "D", "D": "U", "L": "R", "R": "L"}


def move_to_step(move):
    if "'" in move:
        return move[0], -1
    elif "2" in move:
        return move[0], 2
    else:
        return move[0], 1


def moves_to_steps(moves):
    for move in moves:
        yield move_to_step(move)


def prune_moves(moves):
    steps = list(moves_to_steps(moves))
    groups: list[dict[str, int]] = []
    for i, (face, rotations) in enumerate(steps):
        if i != 0 and face in groups[-1]:
            groups[-1][face] += rotations
        else:
            if i != 0 and [OPPOSITE_FACES[face]] == list(groups[-1].keys()):
                # The group should have only one key (the opposite face)

                if face not in groups[-1]:
                    groups[-1][face] = rotations
                else:
                    groups[-1][face] += rotations
            else:
                groups.append({face: rotations})

    result = []
    for group in groups:
        for face, rotations in group.items():
            rotations = rotations % 4
            if rotations != 0:
                result.append(face + {1: "", 2: "2", 3: "'"}[rotations])

    return result

# The next group has to have a different type (another pair of axes)
