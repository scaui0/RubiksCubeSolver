from pathlib import Path

from . import Database
from ... import Edge, Corner
from ...indexing import CombinationIndexer, UnorderedPairSetIndexer, get_corner_orientation, get_corner_index, \
    get_edge_orientation, get_edge_index, PermutationIndexer


BINARY_TO_DECIMAL_MULTIPLIERS = (1024, 512, 256, 128, 64, 32, 16, 8, 4, 2, 1)


# 1. edge_orientation
# 2. corner_orientation, edge_index (FR, FL, BL, and BR)
# 3. some tetrad pairs...
# 4.


class G1(Database):
    def __init__(self):
        super().__init__(Path(__file__).parent / "dbs/thistlethwaite/G1.pdb")

    def get_database_index(self, cube):
        return sum(
            a * b for a, b in zip(tuple(get_edge_orientation(cube))[:-1], BINARY_TO_DECIMAL_MULTIPLIERS)
        )


class G2(Database):
    def __init__(self):
        super().__init__(Path(__file__).parent / "dbs/thistlethwaite/G2.pdb")  # Size: 1082565
        self.combination_indexer = CombinationIndexer(12, 4)

    def get_database_index(self, cube):
        combo_index = 0
        edge_combo = [0] * 4
        for i, edge_index in enumerate(get_edge_index(cube)):
            if combo_index >= 4:
                break

            if edge_index in (4, 5, 6, 7):  # Edge.FR, Edge.FL, Edge.BL, Edge.BR
                edge_combo[combo_index] = i
                combo_index += 1

        rank = self.combination_indexer.rank(tuple(edge_combo))
        corner_orientations = tuple(get_corner_orientation(cube))

        orientation_sum = (
                corner_orientations[0] * 729 +
                corner_orientations[1] * 243 +
                corner_orientations[2] * 81 +
                corner_orientations[3] * 27 +
                corner_orientations[4] * 9 +
                corner_orientations[5] * 3 +
                corner_orientations[6]
        )

        return rank * (3 ** 7) + orientation_sum


class G3(Database):
    def __init__(self):
        super().__init__(Path(__file__).parent / "dbs/thistlethwaite/G3.pdb")
        self.pair_set_indexer = UnorderedPairSetIndexer(8)
        self.combination_indexer = CombinationIndexer(8, 4)

    def get_tetrad_pair(self, cube, corner_1, corner_2):
        combo_index = 0

        result = [None, None]

        for i, corner_index in enumerate(get_corner_index(cube)):
            if combo_index >= 2:
                break

            if corner_index in (corner_1, corner_2):
                result[combo_index] = i
                combo_index += 1

        return result

    def get_database_index(self, cube):
        tetrad_pairs = [
            self.get_tetrad_pair(cube, Corner.ULB, Corner.URF),
            self.get_tetrad_pair(cube, Corner.DLF, Corner.DRB),
            self.get_tetrad_pair(cube, Corner.URB, Corner.ULF),
            self.get_tetrad_pair(cube, Corner.DLB, Corner.DRF)
        ]

        corner_rank = self.pair_set_indexer.rank(tetrad_pairs)

        edge_map: list[None | int] = [None] * 12
        edge_map[Edge.UB] = 0
        edge_map[Edge.UR] = 1
        edge_map[Edge.UF] = 2
        edge_map[Edge.UL] = 3
        edge_map[Edge.DF] = 4
        edge_map[Edge.DL] = 5
        edge_map[Edge.DB] = 6
        edge_map[Edge.DR] = 7

        edge_combo = []

        for i, edge_index in enumerate(get_edge_index(cube)):
            if len(edge_combo) >= 4:
                break

            if edge_index in (Edge.UB, Edge.UF, Edge.DF, Edge.DB):
                edge_combo.append(edge_map[i])

        edge_rank = self.combination_indexer.rank(tuple(edge_combo))

        parity = 0
        for i_index in (get_corner_index(cube)):
            for j_index in (get_corner_index(cube)):
                parity ^= i_index < j_index

        return (edge_rank * 2520 + corner_rank) * 2 + parity


class G4(Database):
    def __init__(self):
        super().__init__(Path(__file__).parent / "dbs/thistlethwaite/G4.pdb")
        self.permutation_indexer = PermutationIndexer(4)
        self.partial_permutation_indexer = PermutationIndexer(4, 2)

    def get_database_index(self, cube):
        edge_map = [0] * 12

        # M slice
        edge_map[Edge.UB] = 0
        edge_map[Edge.UF] = 1
        edge_map[Edge.DF] = 2
        edge_map[Edge.DB] = 3

        # S slice
        edge_map[Edge.UR] = 0
        edge_map[Edge.UL] = 1
        edge_map[Edge.DL] = 2
        edge_map[Edge.DR] = 3

        # E slice

        edge_map[Edge.FR] = 0
        edge_map[Edge.FL] = 1
        edge_map[Edge.BL] = 2
        edge_map[Edge.BR] = 3

        edge_indexes = tuple(get_edge_index(cube))

        m = [
            edge_map[edge_indexes[Edge.UB]],
            edge_map[edge_indexes[Edge.UF]],
            edge_map[edge_indexes[Edge.DF]],
            edge_map[edge_indexes[Edge.DB]]
        ]
        s = [
            edge_map[edge_indexes[Edge.UR]],
            edge_map[edge_indexes[Edge.UL]],
            edge_map[edge_indexes[Edge.DL]],
            edge_map[edge_indexes[Edge.DR]]
        ]
        e = [
            edge_map[edge_indexes[Edge.FR]],
            edge_map[edge_indexes[Edge.FL]]
        ]

        m_rank = self.permutation_indexer.rank(tuple(m))
        s_rank = self.permutation_indexer.rank(tuple(s))
        e_rank = self.partial_permutation_indexer.rank(tuple(e))

        edge_rank = m_rank * 288 + s_rank * 12 + e_rank

        corner_map = [0] * 12

        corner_map[Corner.ULB] = 0
        corner_map[Corner.URF] = 1
        corner_map[Corner.DLF] = 2
        corner_map[Corner.DRB] = 3

        corner_map[Corner.URB] = 0
        corner_map[Corner.ULF] = 1
        corner_map[Corner.DLB] = 2
        corner_map[Corner.DRF] = 3

        corner_indexes = tuple(get_corner_index(cube))

        tetrad1 = [
            corner_map[corner_indexes[Corner.ULB]],
            corner_map[corner_indexes[Corner.URF]],
            corner_map[corner_indexes[Corner.DLF]],
            corner_map[corner_indexes[Corner.DRB]]
        ]
        urb = corner_map[corner_indexes[Corner.URB]]
        tetrad1_rank = self.permutation_indexer.rank(tuple(tetrad1))
        corner_rank = tetrad1_rank * 4 + urb

        return edge_rank * 96 + corner_rank
