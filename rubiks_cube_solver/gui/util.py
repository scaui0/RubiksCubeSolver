def cube_cords(size=50):
    for i in range(54):
        if 0 <= i <= 8:
            line = i // 3
            x = 3 + (i % 3)
        elif 9 <= i <= 44:
            square = (i - 9) // 9
            i_in_square = i - (square + 1) * 9
            y_in_square = i_in_square // 3
            x_in_square = i_in_square % 3

            line = y_in_square + 3
            x = x_in_square + square * 3
        elif 45 <= i:
            i_in_square = i - 5 * 9
            line = 6 + (i_in_square // 3)
            x = 3 + (i_in_square % 3)
        else:
            assert False

        yield (x * size, line * size), ((x + 1) * size, (line + 1) * size)


def get_original_index(nested_list, flat_index):
    count = 0
    for i, sublist in enumerate(nested_list):
        if count + len(sublist) > flat_index:
            return i
        count += len(sublist)
    return count
