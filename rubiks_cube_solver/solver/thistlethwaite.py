from functools import cache
from time import monotonic

from .pdb.thistlethwaite import G1, G2, G3, G4
from .. import new, run_moves, run_move, MOVE_TO_OPPOSITE, random_moves, FACE_MOVES, is_solved


class CubeSolveError(Exception):
    pass


ALLOWED_MOVES_FOR_GROUP = (
    ("L", "L'", "L2", "R", "R'", "R2", "U", "U'", "U2", "D", "D'", "D2", "F", "F'", "F2", "B", "B'", "B2"),
    ("L", "L'", "L2", "R", "R'", "R2", "U", "U'", "U2", "D", "D'", "D2", "F2", "B2"),
    ("L2", "R2", "U", "U'", "U2", "D", "D'", "D2", "F2", "B2"),
    ("L2", "R2", "U2", "D2", "F2", "B2")
)


class CubeSolver:
    def __init__(self):
        self.databases = (
            G1(),
            G2(),
            G3(),
            G4()
        )

    @cache
    def get(self, cube, part):
        return self.databases[part - 1].get(cube)

    def _solve(self, cube, num_moves_before, last_move, threshold, part, max_depth):
        if num_moves_before > max_depth:
            print("Max depth reached!")
            return False, set()

        h = self.get  # Heuristic guesses how many steps it will take to solve the cube.

        exceeded_values = set()

        children = {
            m: (num_moves_before + 1, h(run_move(cube, m), part))
            for m in ALLOWED_MOVES_FOR_GROUP[part - 1]
            if not (last_move == m or MOVE_TO_OPPOSITE[last_move] == m)
        }

        for move, (curr_g, curr_h) in sorted(children.items(), key=lambda x: x[1][0] + x[1][1]):  # Sort by f-score
            if curr_h == 0:
                return True, [move]

            curr_f = curr_g + curr_h
            if curr_f <= threshold:
                # Explore its children.
                child_response = self._solve(run_move(cube, move), num_moves_before + 1, move, threshold, part,
                                             max_depth)
                if child_response[0]:
                    return True, [move] + child_response[1]
                exceeded_values.update(child_response[1])
            else:
                exceeded_values.add(curr_f)

        return False, exceeded_values

    def _solve_part(self, cube, part, verbose=True):
        max_depth = 14 if part == 3 else 20
        threshold = self.get(cube, part)
        if verbose:
            print(f"Threshold: {threshold}")
        while True:
            has_solution, other = self._solve(cube, 0, None, threshold, part, max_depth)
            if has_solution:
                return other
            next_threshold = min(other)
            if verbose:
                print(f"Increased threshold from {threshold} to {next_threshold}")
            threshold = next_threshold

    def solve_iter(self, cube, verbose):
        for part in range(4):
            part_solved = self._solve_part(cube, part, verbose)
            cube = run_moves(cube, part_solved)
            yield part_solved

            if is_solved(cube):
                return

    def solve(self, cube, verbose):
        all_moves = []
        for p, part_solved in enumerate(self.solve_iter(cube, verbose), 1):
            all_moves.extend(part_solved)
            if verbose:
                print(f"G{p}: {"".join(part_solved)}")

        return all_moves

#
# def solve_thistlethwaite(cube, verbose):
#     cube_solver = CubeSolver()
#     all_moves = []
#     for part in range(1, 5):
#         solved_for_part = cube_solver._solve_part(cube, part, verbose)
#         all_moves.extend(solved_for_part)
#         cube = run_moves(cube, solved_for_part)
#
#         if verbose:
#             print(f"G{part}: {"".join(solved_for_part)}")
#
#         if is_solved(cube):
#             if verbose:
#                 print(f"Canceled after part {part} because cube is already solved!")
#             break
#     return all_moves


# def main():
#     cube_solver = CubeSolver()
#     moves = random_moves(10, FACE_MOVES)
#     # moves = ["R2", "U", "L'", "F", "U2", "F2", "B'", "D"]
#     cube = run_moves(new(), moves)
#
#     print(f"Moves: {moves}")
#
#     all_moves = []
#     start_time = monotonic()
#
#     for part in range(1, 5):
#         # print()
#         solved_for_part = cube_solver._solve_part(cube, part, True)
#         all_moves.extend(solved_for_part)
#         cube = run_moves(cube, solved_for_part)
#         print(f"G{part}", solved_for_part)
#
#     print(f"Took: {monotonic() - start_time}")
#     print(f"Solution: {all_moves}")
