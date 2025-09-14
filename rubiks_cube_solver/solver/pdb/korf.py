from pathlib import Path

from rubiks_cube_solver.indexing import get_corner_index_and_orientation, get_edge_index_and_orientation, \
    get_edge_index, PermutationIndexer
from rubiks_cube_solver.solver.pdb import Database


class CornerPDB(Database):
    def __init__(self):
        super().__init__(file_path=Path(__file__).parent / "dbs/corner.pdb")  # 88_179_841
        # Usually 88_179_840, but the file is one byte bigger.

        self.corner_perm_indexer = PermutationIndexer(8)

    def get_database_index(self, cube):
        corner_permutations, corner_orientations = zip(*get_corner_index_and_orientation(cube))
        corner_permutations = tuple(corner_permutations)
        corner_orientations = tuple(corner_orientations)
        # The others dictate the last orientation because the sum of all orientation % 3 == 0

        rank = self.corner_perm_indexer.rank(corner_permutations)
        # orientation_sum = sum(corner_orientations[i] * (3 ** (6 - i)) for i in range(7))
        orientation_sum = (
                corner_orientations[0] * 729
                + corner_orientations[1] * 243
                + corner_orientations[2] * 81
                + corner_orientations[3] * 27
                + corner_orientations[4] * 9
                + corner_orientations[5] * 3
                + corner_orientations[6]
        )

        # p * 3^7 + o
        return rank * 2187 + orientation_sum


class BaseEdgePDB(Database):
    def __init__(self, file_path):
        super().__init__(file_path)
        self.permutation_indexer = PermutationIndexer(12, 7)

    def get_database_index(self, cube, part=1):
        edge_permutations, edge_orientations = [0] * 7, [0] * 7
        if part == 1:
            for i, (edge_index, edge_orientation) in enumerate(get_edge_index_and_orientation(cube)):
                if edge_index < 7:
                    edge_permutations[edge_index] = i
                    edge_orientations[edge_index] = edge_orientation
        elif part == 2:
            for i, (edge_index, edge_orientation) in enumerate(get_edge_index_and_orientation(cube)):
                if edge_index > 4:
                    edge_permutations[edge_index - 5] = i
                    edge_orientations[edge_index - 5] = edge_orientation

        rank = self.permutation_indexer.rank(tuple(edge_permutations))
        orientation_sum = sum(edge_orientations[i] * (2 ** (6 - i)) for i in range(7))

        return rank * 128 + orientation_sum


class EdgeG1PDB(BaseEdgePDB):
    def __init__(self):
        super().__init__(Path(__file__).parent / "dbs/edgeG1.pdb")

    def get(self, cube):
        return self.data.get(self.get_database_index(cube, 1))


class EdgeG2PDB(BaseEdgePDB):
    def __init__(self):
        super().__init__(Path(__file__).parent / "dbs/edgeG2.pdb")

    def get(self, cube):
        return self.data.get(self.get_database_index(cube, 2))


class EdgePermutationPDB(Database):
    def __init__(self):
        super().__init__(Path(__file__).parent / "dbs/edge_perm.pdb")
        self.permutation_indexer = PermutationIndexer(12)

    def get_database_index(self, cube):
        return self.permutation_indexer.rank(tuple(get_edge_index(cube)))
