import itertools
from collections import Counter

from ..indexing import is_cube_valid


def new_correction(predicted_colors, raw_colors, callback):
    if len(predicted_colors) != len(raw_colors):
        raise ValueError("`predicted_colors` does not have the same `len` as `raw_colors`!")

    c = tuple(Counter(predicted_colors).values())
    if c.count(9) != 4 or c.count(8) != 1 or c.count(10) != 1:
        raise ValueError("Can't correct colors, more than one facelet is positioned incorrectly!")

    positions_of_ten_facelet_color = tuple(i for i, c in enumerate(predicted_colors) if predicted_colors.count(c) > 9)
    eight_facelet_color = tuple(c for c in set(predicted_colors) if predicted_colors.count(c) < 9)[0]

    possible_cubes = []
    for position in positions_of_ten_facelet_color:
        new_cube = list(predicted_colors)
        new_cube[position] = eight_facelet_color

        if is_cube_valid(new_cube):
            possible_cubes.append((tuple(new_cube), position))

    if len(possible_cubes) == 0:
        raise ValueError("Can't correct colors! No solution found.")

    if len(possible_cubes) == 1:
        return possible_cubes[0][0]

    print(eight_facelet_color)
    possibility_of_match = []
    for cube, changed_position in possible_cubes:
        print(callback(*raw_colors[changed_position]))
        possibility_of_match.append((cube, callback(*raw_colors[changed_position])[eight_facelet_color]))

    # Return the cube for which the corrected position matches the missing color most
    return max(possibility_of_match, key=lambda x: x[1])[0]


def new_complex_correction(predicted_colors, raw_colors, callback):
    # TODO: finish this algorithm. Because documentation and the complexity of this, I wasn't able to finish.
    if len(predicted_colors) != len(raw_colors):
        raise ValueError("`predicted_colors` does not have the same `len` as `raw_colors`!")

    color_occurs = {c: predicted_colors.count(c) for c in set(predicted_colors)}
    too_much_colors = tuple(c for c, t in color_occurs.items() if t > 9)
    deficit_colors = tuple(c for c, t in color_occurs.items() if t < 9)

    too_much_positions_with_colors = {i: c for i, c in enumerate(predicted_colors) if c in too_much_colors}
    too_much_positions = tuple(too_much_positions_with_colors.keys())
    too_much_positions_per_color = Counter(too_much_positions_with_colors.values())

    too_much_probabilities = {i: callback(r, g, b) for i, (r, g, b) in enumerate(raw_colors) if i in too_much_positions}

    cubes = []
    for deficit_colors_permutation in itertools.permutations(deficit_colors):
        for positions in itertools.product(*[range(x) for x in too_much_positions_per_color.values()]):
            print(positions)
            cube = list(predicted_colors)
            for p in positions:
                cube[p] = deficit_colors_permutation[0]  # Why 0?
                # TODO: add probabilities to cubes and take the most likely cube.
                #  Then check with more than one deficit color!

            cubes.append(cube)

    print(cubes, len(cubes))

# Jede Position einmal der Defizitfarbe zuordnen und dann die Wahrscheinlichkeit erstellen.

if __name__ == '__main__':
    COLORS = ((255, 255, 255), (0, 0, 0), (0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 216, 0))

    def color_difference_probs_float(r, g, b):
        def diff(c1, c2):
            return abs(c1[0] - c2[0]) + abs(c1[1] - c2[1]) + abs(c1[2] - c2[2])

        diffs = [diff((r, g, b), color) for color in COLORS]
        max_diff = 255 * 3
        similarities = [max_diff - d for d in diffs]
        total = sum(similarities)

        return [s / total for s in similarities]

    def most_probable_color(r, g, b):
        probs = color_difference_probs_float(r, g, b)
        return probs.index(max(probs))

    W, O, G, R, B, Y = COLORS
    colors = [W] * 9 + [O] * 9 + [G] * 8 + [[0, 120, 0]] + [R] * 8 + [(100, 0, 0)] + [B] * 9 + [Y] * 9

    print(
        new_complex_correction(
            tuple(most_probable_color(r, g, b) for r, g, b in colors),
            colors,
            color_difference_probs_float
        )
    )

    # print(new_correction(
    #     tuple([0] * 8 + [1] * 10 + [2] * 9 + [3] * 9 + [4] * 9 + [5] * 9),
    #     tuple([0.4] + [0] * 7 + [1] * 10 + [2] * 9 + [3] * 9 + [4] * 9 + [5] * 9),
    #     lambda x: [c - x for c in (0, 1, 2, 3, 4, 5)]
    # ))
