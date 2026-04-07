from enum import Enum

import uvicorn

from .color_correction.new import new_correction
from .color_detection import ColorDetection
from .solver import KorfCubeSolver, ThistlethwaiteCubeSolver, solve_kociemba
from .solver.kociemba import solve_kociemba_async


class SolvingAlgorithm(Enum):
    KORF = 0
    THISTLETHWAITE = 1
    KOCIEMBA = 2


class CorrectionAlgorithm(Enum):
    SIMPLE = 0
    COMPLEX = 1
    NEW = 2


class EntryPoint:
    def __init__(self):
        self.color_detection: ColorDetection | None = None

    def initialize_color_detection(self, force=False):
        if force or self.color_detection is None:
            self.color_detection = ColorDetection()

    def solve(self, cube, algorithm=SolvingAlgorithm.KOCIEMBA, *, verbose=False):
        match algorithm:
            case SolvingAlgorithm.KORF:
                return KorfCubeSolver().solve(cube)
            case SolvingAlgorithm.THISTLETHWAITE:
                return ThistlethwaiteCubeSolver().solve(cube, verbose=verbose)
            case SolvingAlgorithm.KOCIEMBA:
                return solve_kociemba(cube)
            case _:
                raise TypeError(f"Invalid solving algorithm {algorithm}!")

    async def solve_kociemba_async(self, cube):
        return await solve_kociemba_async(cube)

    def predict_colors(self, *colors):
        self.initialize_color_detection()
        return self.color_detection.predict_colors(colors)

    def generate_dependencies(self, ai=True, verbose=False):
        from rubiks_cube_solver.utils.generate_transitions import main as generate_transitions
        from rubiks_cube_solver.color_detection.generate_model import generate_model

        for action, text, run in (
                (generate_transitions, "Generating Move Transitions...", True),
                (generate_model, "Generating Color Detection Model...", ai)
        ):
            if run:
                if verbose:
                    print(text)
                action()
        if verbose:
            print("Done!")

    def start_api(self, host, port, **kwargs):
        from .api import app as api
        uvicorn.run(api, host=host, port=port, **kwargs)

    def start_gui(self):
        from .old_gui import start_gui
        start_gui()

    def prune(self, moves):
        from .utils.move_pruner import prune_moves
        return prune_moves(moves)

    def correct_colors(self, colors, algorithm=CorrectionAlgorithm.COMPLEX):
        self.initialize_color_detection()
        match algorithm:
            # case CorrectionAlgorithm.SIMPLE:
            #     return simple_correction(
            #         self.color_detection.predict_probabilities(colors),
            #         colors,
            #         self.color_detection.predict_color,
            #         6,
            #         (0, 1, 2, 3, 4, 5)
            #     )
            # case CorrectionAlgorithm.COMPLEX:
            #     return complex_correction(
            #         self.color_detection.predict_colors(colors),
            #         colors,
            #         (0, 1, 2, 3, 4, 5),
            #         self.color_detection.predict_color_probabilities
            #     )
            case CorrectionAlgorithm.NEW:
                probabilities = self.color_detection.predict_probabilities(colors)
                callback = lambda r, g, b: probabilities[colors.index([r, g, b])]
                return new_correction(
                    self.color_detection.predict_colors(colors),
                    colors,
                    callback
                )

            case _:
                raise TypeError(f"Invalid correction algorithm {algorithm}!")
