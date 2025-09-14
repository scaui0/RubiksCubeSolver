import logging
import time
from typing import Annotated

from pydantic import IPvAnyAddress
from typer import Option, Argument, Typer, BadParameter

from rubiks_cube_solver import run_moves, new, random_moves, FACE_MOVES, is_solved
from rubiks_cube_solver.entry_point import EntryPoint, SolvingAlgorithm



entry_point = EntryPoint()
app = Typer(no_args_is_help=True)


def _moves_to_string(moves):
    return " ".join(moves)


def _solve_cube(moves, algorithm, algorithm_name, verbose):
    start_time = time.perf_counter()
    print("Started solving...")
    solution = entry_point.solve(run_moves(new(), _prepare_moves(moves)), algorithm, verbose=verbose)
    print(
        f"Solved cube using {algorithm_name}: {_moves_to_string(solution)}"
    )
    print(f"Took: {time.perf_counter() - start_time:.5} seconds")


def _prepare_moves(moves: list[str], random_moves_allowed=True):
    if len(moves) == 1:
        try:
            random_moves_count = int(moves[0])
        except ValueError:
            if len(moves[0]) > 2 and isinstance(moves[0], str):  # More than one move
                moves = moves[0].split(" ")
        else:
            if random_moves_allowed:
                moves = random_moves(random_moves_count, FACE_MOVES)
                print(f"Random moves are: {_moves_to_string(moves)}")
            else:
                raise BadParameter(
                    f"Invalid move {moves}."
                    f" You should pass either a list of single moves or a string of multiple moves"
                )

    return moves


@app.command("korf",
             help="Solves the cube with the given moves using korfs algorithm."
             )
def korf(
        moves: list[str] = Argument(
            help="The moves to run before solving. If a number is given, the moves are replaced with random moves"
        ),
        verbose: bool = Option(False, "--verbose", "-v", help="Turn on verbosity.")
):
    _solve_cube(moves, SolvingAlgorithm.KORF, "Korfs Algorithm", verbose)


@app.command(
    "thistlethwaite",
    help="Solves the cube with the given moves using thistlethwaites algorithm."
)
def thistlethwaite(
        moves: list[str] = Argument(
            help="The moves to run before solving. If a number is given, the moves are replaced with random moves"
        ),
        verbose: bool = Option(False, "--verbose", "-v", help="Turn on verbosity."),
):
    _solve_cube(
        moves, SolvingAlgorithm.THISTLETHWAITE, "Thistlethwaites Algorithm", verbose
    )


@app.command(
    "kociemba", help="Solves the cube with the given moves using kociemba algorithm."
)
def kociemba(moves: list[str] = Argument(
    help="The moves to run before solving. If a number is given, the moves are replaced with random moves."
)):
    _solve_cube(
        moves, SolvingAlgorithm.KOCIEMBA, "Kociemba Algorithm", False
    )


@app.command("prune", help="Prunes the given moves.")
def prune(moves: list[str] = Argument(None)):
    if moves is None:
        moves = input("Moves >>> ").split()
    print(_moves_to_string(
        entry_point.prune(moves)
    ))


@app.command("loop", help="How many times can you run this moves until the cube is solved again")
def loop(moves: list[str], limit: int = 10_000):
    moves = _prepare_moves(moves)
    cube = new()
    i = 0
    while i != limit:
        cube = run_moves(cube, moves)
        i += 1
        if is_solved(cube):
            break
    print(f"The moves {_moves_to_string(moves)} ran {i} times until the cube was solved again.")



@app.command("to-string", help="Tool to recreate moves from a string. Developer only!")
def to_string(moves: list[str]):
    moves[0] = moves[0][1:]
    del moves[-1]
    print(_moves_to_string(moves))


@app.command("gui", help="Starts the GUI")
def gui():
    entry_point.start_gui()


@app.command("deps", help="Generates the dependencies like the color detection model")
def deps(ai: bool = Option(True, help="Whether to retrain the color detection ai")):
    entry_point.generate_dependencies(ai, verbose=True)


def _validate_host(host):
    if host == "localhost":
        return host
    try:
        IPvAnyAddress(host)
    except ValueError:
        raise BadParameter(f"Invalid host: {host}")
    return host


@app.command("api", help="Starts the API.")
def api(
        host: str = Argument("192.168.137.1", callback=_validate_host),
        port: int = Argument(3457, min=1, max=65535),
):
    # import rubiks_cube_solver._preload_tensorflow
    import uvicorn

    from rubiks_cube_solver.api.new import app
    uvicorn.run(app, port=port, host=host)


@app.command("api-gui", help="Start the API-GUI manager.")
def api_gui(
        host: str = Argument("192.168.137.1", help="The host for the API.", callback=_validate_host),
        port: int = Argument(3457, help="The port for the API.", min=1, max=65535),
        screen: int = Option(-1, help="Which screen to use in fullscreen."),
        fullscreen: bool = Option(True, help="If the app should open in fullscreen."),
        automatic_mode: bool = Option(False, "--auto", help="Start in automatic mode."),
        use_logging: bool = Option(True, "--logging/--no-logging", help="Whether to use logging.")
):
    if use_logging:
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M'
        )

    from rubiks_cube_solver.gui import main

    main(screen, fullscreen, automatic_mode, host, port)


ai = Typer(no_args_is_help=True)

COLOR_NAMES = ["White", "Orange", "Green", "Red", "Blue", "Yellow"]


def _make_prediction_table(probabilities):
    header = " | ".join(f"{name:^7}" for name in COLOR_NAMES)
    values = " | ".join(f"{prob:^7.1f}" for prob in probabilities)
    return header + "\n" + values


@ai.command("session", help="Starts a new interactive ai session.")
def ai_session():
    entry_point.initialize_color_detection()
    while True:
        user_input = input(">>> ").split(" ")
        if user_input == [""]:
            return

        if len(user_input) != 3:
            print(f"Invalid numbers: expected 3, got {len(user_input)}. Numbers are separated with spaces.")
            continue
        try:
            r, g, b = tuple(map(int, user_input))
        except ValueError:
            print("Can't convert input to numbers!")
            continue
        if not all(0 <= v <= 255 for v in (r, g, b)):
            print("Value not in range(0, 255)!")
            continue

        ai_predict(r, g, b)  # Just calls another command with a similar function.


@ai.command("predict", help="Predicts the color of the gives RGB values.")
def ai_predict(
        r: int = Argument(min=0, max=255),
        g: int = Argument(min=0, max=255),
        b: int = Argument(min=0, max=255)
):
    probabilities = entry_point.predict_color_probabilities(r, g, b)
    predicted_color = entry_point.predict_color(r, g, b)

    print(_make_prediction_table(p * 100 for p in probabilities))
    print(f"Predicted: {COLOR_NAMES[predicted_color]}")


app.add_typer(ai, name="ai", help="The AI subcommand for interacting with the color detection model.")

if __name__ == '__main__':
    app()
