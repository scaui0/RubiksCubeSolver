from .enums import COLOR_FROM_SHORTCODE
from .indexing import is_cube_valid


INFO = """You will be asked to input every face after each other.
Faces:     Each face:
  0          0 1 2
1 2 3 4      3 4 5
  5          6 7 8
"""


def input_cube(show_info=True, only_valid=False, retry_when_incorrect=True):
    if show_info:
        print(INFO)

    while True:
        raw_cube = ""
        for i in range(6):
            raw_cube = raw_cube + input(f"Face {i + 1}/6: ")

        cube = tuple(map(COLOR_FROM_SHORTCODE.get, raw_cube))

        if only_valid and not is_cube_valid(cube):
            if retry_when_incorrect:
                print("Invalid cube. Retry.")
            else:
                raise ValueError("Cube is invalid!")
        else:
            break
    return cube
