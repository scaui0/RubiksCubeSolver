from functools import cache

from .pdb.korf import CornerPDB, EdgeG1PDB, EdgeG2PDB
from .. import run_move, MOVE_TO_OPPOSITE, FACE_MOVES


class CubeSolveError(Exception):
    pass


class CubeSolver:
    def __init__(self):
        self.databases = [CornerPDB(), EdgeG1PDB(), EdgeG2PDB()]

    @cache
    def get(self, cube):
        return max(db.get(cube) for db in self.databases)

    def _solve(self, cube, num_moves_before, last_move, threshold):
        h = self.get  # Heuristic guesses how many steps it will take to solve the cube.

        exceeded_values = set()

        children = {
            m: (num_moves_before + 1, h(run_move(cube, m)))
            for m in FACE_MOVES
        }

        for move, (curr_g, curr_h) in sorted(children.items(), key=lambda x: x[1][0] + x[1][1]):  # Sort by f-score
            if last_move == move or MOVE_TO_OPPOSITE[last_move] == move:
                continue

            if curr_h == 0:
                return True, [move]
            # print(f"{curr_g=}, {curr_h=}")

            curr_f = curr_g + curr_h
            if curr_f <= threshold:
                # Explore its children.
                child_response = self._solve(run_move(cube, move), num_moves_before + 1, move, threshold)
                if child_response[0]:
                    return True, [move] + child_response[1]
                exceeded_values.update(child_response[1])
            else:
                exceeded_values.add(curr_f)

        return False, exceeded_values

    def solve(self, cube, verbose=False):
        threshold = self.get(cube)
        if verbose:
            print(f"Threshold: {threshold}")
        while True:
            has_solution, other = self._solve(cube, 0, None, threshold)
            if has_solution:
                return other
            next_threshold = min(other)
            if verbose:
                print(f"Increased threshold from {threshold} to {next_threshold}")
            threshold = next_threshold
