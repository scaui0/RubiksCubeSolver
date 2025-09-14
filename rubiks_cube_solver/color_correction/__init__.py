def complex_correction(predicted_colors, colors_raw, all_colors, probability_callback):
    result_colors = list(predicted_colors)

    color_should_occur = len(predicted_colors) // len(all_colors)
    excess_color_positions = [
        i for i, c in enumerate(predicted_colors) if predicted_colors.count(c) > color_should_occur
    ]
    deficit_color = {
        i: color_should_occur - predicted_colors.count(c)
        for i, c in enumerate(all_colors)
        if predicted_colors.count(c) < color_should_occur
    }

    probability_of_match_with_deficit_color = []  # [(probability, deficit_color, excess_color)]
    for c in excess_color_positions:
        probabilities = probability_callback(*colors_raw[c])
        probabilities = [(v, i, c) for i, v in enumerate(probabilities) if i in deficit_color]
        probability_of_match_with_deficit_color.append(probabilities)

    for probabilities in sorted(probability_of_match_with_deficit_color, key=lambda x: max(v[0] for v in x)):
        for probability_of_match, matching_deficit_color, c in sorted(probabilities, reverse=True):
            if matching_deficit_color in deficit_color and deficit_color[matching_deficit_color] > 0:
                result_colors[c] = matching_deficit_color
                deficit_color[matching_deficit_color] -= 1
                break

    return result_colors


def simple_correction(predicted_colors, raw_colors, callback, num_colors, all_colors):
    if len(predicted_colors) != len(raw_colors):
        raise ValueError("`predicted_colors` does not have the same `len` as `raw_colors`!")

    num_color_occurs = len(predicted_colors) // num_colors
    duplicate_positions = {i for i, x in enumerate(predicted_colors) if predicted_colors.count(x) > num_color_occurs}
    # The positions of colors that exist more than they should.

    if len(duplicate_positions) == 0:
        return predicted_colors

    missing_color = [c for c in all_colors if predicted_colors.count(c) < num_color_occurs]
    if len(missing_color) > 1:
        raise ValueError("Invalid input data! More than one color is missing!")
    else:
        missing_color = missing_color[0]

    color_probabilities = {i: callback(*raw_colors[i]) for i in duplicate_positions}
    relevant_probabilities = {i: p[missing_color] for i, p in color_probabilities.items()}
    wrong_position = max(relevant_probabilities, key=relevant_probabilities.get)
    return tuple(predicted_colors[i] if i != wrong_position else missing_color for i in range(len(raw_colors)))
