import math
from collections import Counter
from functools import cache

from rubiks_cube_solver import Color
from rubiks_cube_solver.cube import CORNERS, SOLVED_CORNERS, EDGES, SOLVED_EDGES


def get_corner_index_and_orientation(cube):
    for positions in CORNERS:
        colors = cube[positions[0]], cube[positions[1]], cube[positions[2]]
        for i, (solved_colors, solved_colors_set) in enumerate(SOLVED_CORNERS):
            if set(colors) == solved_colors_set:
                yield i, colors.index(solved_colors[0])
                break


def get_corner_index(cube):
    return (x[0] for x in get_corner_index_and_orientation(cube))


def get_corner_orientation(cube):
    return (x[1] for x in get_corner_index_and_orientation(cube))


def get_edge_index_and_orientation(cube):
    for positions in EDGES:
        colors = cube[positions[0]], cube[positions[1]]
        for i, solved_colors in enumerate(SOLVED_EDGES):
            if set(colors) == set(solved_colors):
                yield i, colors.index(solved_colors[0])
                break


def get_edge_index(cube):
    return (x[0] for x in get_edge_index_and_orientation(cube))


def get_edge_orientation(cube):
    return (x[1] for x in get_edge_index_and_orientation(cube))


def parity(perm):
    return sum(
        1 for i in perm
        for j in perm
        if i < j
    ) % 2


def all_different(args):
    args = tuple(args)
    return len(set(args)) == len(args)


def all_equal(args):
    return len(set(args)) == 1


CENTER_POSITIONS = (4, 13, 22, 31, 40, 49)
OPPOSITE_CENTER_POSITIONS = {
    4: 49,
    49: 4,
    13: 31,
    31: 13,
    22: 40,
    40: 22
}
OPPOSITE_COLORS = {
    Color.RED: Color.ORANGE,
    Color.ORANGE: Color.RED,
    Color.BLUE: Color.GREEN,
    Color.GREEN: Color.BLUE,
    Color.WHITE: Color.YELLOW,
    Color.YELLOW: Color.WHITE
}


def centers_are_valid(cube):
    center_colors = tuple(cube[i] for i in CENTER_POSITIONS)
    for pos, color in zip(CENTER_POSITIONS, center_colors):
        if cube[OPPOSITE_CENTER_POSITIONS[pos]] != OPPOSITE_COLORS[color]:
            return False

    return True


def is_cube_valid(cube):
    return (
            parity(list(get_corner_index(cube))) == parity(list(get_edge_index(cube)))
            and sum(get_corner_orientation(cube)) % 3 == 0
            and sum(get_edge_orientation(cube)) % 2 == 0
            and all_different(cube[i] for i in CENTER_POSITIONS)
            and all_equal(cube.count(i) for i in range(6))
            and set(Counter(cube).values()) == {9}
            and centers_are_valid(cube)
    )


class PermutationIndexer:
    def __init__(self, n, k=None):
        self.n = n
        self.k = k if k is not None else n

        # Precompute ones-count lookup and factorials
        self.ones_count_lookup = [
            bin(i).count("1") for i in range(1 << n)
        ]
        self.factorials = [
            self._pick(n - 1 - i, self.k - 1 - i) for i in range(self.k)
        ]

    def _pick(self, n, k):
        """Helper to compute pick(n, k) = n! / (n-k)!."""
        if k > n or k < 0:
            return 0
        return math.factorial(n) // math.factorial(n - k)

    @cache
    def rank(self, perm):
        """Calculate the lexicographic rank (index) of a permutation."""
        lehmer = [0] * self.k
        seen = 0

        # The first Lehmer digit is the first digit of the permutation
        lehmer[0] = perm[0]
        seen |= 1 << (self.n - 1 - perm[0])

        for i in range(1, self.k):
            seen |= 1 << (self.n - 1 - perm[i])
            num_ones = self.ones_count_lookup[seen >> (self.n - perm[i])]
            lehmer[i] = perm[i] - num_ones

        # Convert Lehmer code to base-10
        index = sum(lehmer[i] * self.factorials[i] for i in range(self.k))
        return index


# n!/((n-k)!*k!)
def _choose(n, k):
    return 0 if n < k else math.factorial(n) // (math.factorial(n - k) * math.factorial(k))


class CombinationIndexer:
    def __init__(self, n, k=None):
        self.n = n
        self.k = k if k is not None else n

        self.choices = [[_choose(cn, ck) for ck in range(k + 1)] for cn in range(n + 1)]

    @cache
    def rank(self, combination):
        rank = self.choices[self.n][self.k]

        for i in range(self.k):
            rank -= self.choices[self.n - (combination[i] + 1)][self.k - i]

        return rank - 1


class UnorderedPairSetIndexer:
    def __init__(self, n):
        self.n = n
        self.pairs = [[None, None] for _ in range(n * (n - 1) // 2)]
        self.bases = [0] * (n * (n - 1) // 2)

        pair = [None, None]
        self.pairs_counter = 0
        self.generate_pairs(0, pair)

        self.bases[(n - 2) // 2 - 1] = 1
        for i in range((n - 2) // 2 - 2, -1, -1):
            self.bases[i] = self.bases[i + 1] * _choose((n - 2) - 2 * i, 2)

    def generate_pairs(self, pair_index, pair):
        if pair_index == 2:
            self.pairs[self.pairs_counter] = [pair[0], pair[1]]
            self.pairs_counter += 1
            return

        start = 0 if pair_index == 0 else pair[pair_index - 1] + 1

        for i in range(start, self.n):
            pair[pair_index] = i
            self.generate_pairs(pair_index + 1, pair)

    def rank(self, set_):
        rank = 0
        num_remaining = self.n * (self.n - 1) // 2
        remaining = self.pairs.copy()

        for n in range((self.n - 2) // 2):
            remaining_index = 0
            s_pair = set_[n]

            for r in range(num_remaining):
                r_pair = remaining[r]

                if s_pair == r_pair:
                    rank += r * self.bases[n]
                elif (
                        s_pair[0] != r_pair[0]
                        and s_pair[0] != r_pair[1]
                        and s_pair[1] != r_pair[0]
                        and s_pair[1] != r_pair[1]
                ):
                    remaining[remaining_index] = r_pair
                    remaining_index += 1

            num_remaining = remaining_index
        return rank
