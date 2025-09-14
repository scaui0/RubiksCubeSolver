"""
The old color detection. Because of its inaccuracy, it is not used anymore.
"""

from colorsys import rgb_to_hsv
from itertools import islice
from statistics import median

from rubiks_cube_solver import Color


def saturation(color):
    max_c, min_c = max(color), min(color)
    return (max_c - min_c) / max_c


def hue(color):
    return rgb_to_hsv(*color)[0]


def detect_colors(colors: list[tuple[int, int, int]]):
    if len(colors) != 54:
        raise TypeError("len(colors) should be 54!")

    result = {c: [] for c in Color}  # The positions of each color, separated by the determined color.

    color_positions = {i: c for i, c in enumerate(colors)}

    # Step 1: white and yellow
    sums = {i: sum(c) for i, c in color_positions.items()}
    positions_with_high_sum = [p[0] for p in islice(sorted(sums.items(), key=lambda x: x[1], reverse=True), 18)]
    median_saturation = median(saturation(color_positions[p]) for p in positions_with_high_sum)
    for pos in positions_with_high_sum:  # Find white and yellow positions
        determined_color = Color.WHITE if saturation(color_positions[pos]) < median_saturation else Color.YELLOW
        result[determined_color].append(pos)
        del color_positions[pos]

    # Step 2: green and blue
    sums_green_and_blue_channel = {i: g + b for i, (_, g, b) in color_positions.items()}
    positions_with_high_gb_channel_sum = [
        p[0] for p in islice(
            sorted(sums_green_and_blue_channel.items(), key=lambda x: x[1], reverse=True),
            18
        )
    ]
    blue_channel_values = {i: color_positions[i][2] for i in positions_with_high_gb_channel_sum}
    for i, (pos, _) in enumerate(sorted(blue_channel_values.items(), key=lambda x: x[1])):
        determined_color = Color.GREEN if i < 9 else Color.BLUE
        result[determined_color].append(pos)
        del color_positions[pos]

    # Step 3: red and orange
    green_blue_channel_difference = {i: abs(g - b) for i, (_, g, b) in color_positions.items()}
    for i, (pos, _) in enumerate(sorted(green_blue_channel_difference.items(), key=lambda x: x[1])):
        determined_color = Color.RED if i < 9 else Color.ORANGE
        result[determined_color].append(pos)
        del color_positions[pos]

    reversed_colors = {pos: color for color in result for pos in result[color]}
    return [color for _, color in sorted(reversed_colors.items(), key=lambda x: x[0])]


def main():
    colors = [
        (168, 187, 187), (176, 195, 196), (139, 163, 136), (179, 198, 196), (179, 164, 197), (141, 162, 158),
        (181, 196, 192), (168, 172, 191), (130, 143, 174),  # WHITE, 0-8

        (140, 52, 27), (123, 50, 26), (114, 47, 27), (129, 52, 23), (164, 58, 32), (128, 49, 29), (135, 50, 25),
        (134, 51, 28), (134, 51, 29),  # ORANGE, 9-17

        (34, 88, 35), (34, 89, 35), (30, 70, 36), (34, 87, 37), (37, 92, 43), (33, 80, 35), (31, 82, 39), (31, 83, 39),
        (34, 79, 34),  # GREEN, 18-26

        (90, 41, 23), (99, 38, 31), (96, 41, 26), (92, 40, 27), (65, 30, 23), (100, 38, 29), (96, 40, 25),
        (101, 39, 25), (96, 39, 23),  # RED, 27-35

        (24, 49, 83), (23, 45, 82), (24, 39, 73), (24, 46, 84), (28, 53, 96), (23, 45, 85), (22, 48, 85), (24, 47, 88),
        (25, 46, 80),  # BLUE, 36-44

        (144, 119, 54), (158, 126, 61), (158, 128, 61), (150, 126, 55), (158, 120, 60), (158, 120, 63), (150, 130, 55),
        (159, 130, 56), (163, 130, 59)  # YELLOW, 45-53
    ]
    print(detect_colors(colors))

    if __name__ == '__main__':
        main()
