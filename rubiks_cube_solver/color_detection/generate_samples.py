import itertools
import json
import random
from pathlib import Path

from . import COLOR_TO_INT
from ..cube import scramble
from ..indexing import is_cube_valid

RAW_SAMPLES_PATH = Path(__file__).parent / "raw_colors.json"
GENERATED_SAMPLES_PATH = Path(__file__).parent / "color_samples.json"

COLORS = "WOGRBY"

SAMPLES = 1_000_000


def is_valid(keys):
    return is_cube_valid(tuple(map(COLOR_TO_INT.get, keys)))


def sum_iterable(iterable):
    iterable = tuple(iterable)
    return sum(iterable[1:], start=iterable[0])


def process_samples(raw_samples, num_samples, print_state=10_000):
    pools = {
        color: [[r, g, b] for r, g, b, c in raw_samples if c == color]
        for color in COLORS
    }
    for i in range(SAMPLES):
        pool_entries = {
            color: random.choices(pools[color], k=9)
            for color in COLORS
        }
        sample_values = sum_iterable(pool_entries.values())
        sample_keys = sum_iterable([[c] * 9 for c in COLORS])
        sample_merged = list(zip(sample_values, sample_keys))
        sample_shuffled = scramble(sample_merged)
        sample_values_shuffled = tuple(s[0] for s in sample_shuffled)
        sample_keys_shuffled = tuple(s[1] for s in sample_shuffled)

        if is_valid(sample_keys_shuffled):
            yield sample_values_shuffled, sample_keys_shuffled
        else:
            raise ValueError("Invalid cube generated! is_cube_valid function failed!")

        if print_state != 0 and i % print_state == 0:
            print(f"{i}/{num_samples}")


def main():
    GENERATED_SAMPLES_PATH.write_text(
        json.dumps(
            list(
                process_samples(list(itertools.chain(*json.loads(RAW_SAMPLES_PATH.read_text("utf-8")))), SAMPLES)
            ),
            separators=(',', ':')),
        encoding="utf-8"
    )


if __name__ == '__main__':
    main()
