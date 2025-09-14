import enum


STRING_TO_CUBE_FACE = {
    "top": 0,
    "left": 1,
    "front": 2,
    "right": 3,
    "back": 4,
    "bottom": 5
}


class MoveType(enum.StrEnum):
    HORIZONTAL = enum.auto()
    VERTICAL = enum.auto()


class Edge(enum.IntEnum):
    UB = 0
    UR = 1
    UF = 2
    UL = 3

    FR = 4
    FL = 5
    BL = 6
    BR = 7

    DF = 8
    DL = 9
    DB = 10
    DR = 11


class Corner(enum.IntEnum):
    ULB = 0
    URB = 1
    URF = 2
    ULF = 3
    DLF = 4
    DLB = 5
    DRB = 6
    DRF = 7


class Color(enum.IntEnum):
    WHITE = 0
    ORANGE = 1
    GREEN = 2
    RED = 3
    BLUE = 4
    YELLOW = 5

    def __repr__(self):
        return self.name[0]


COLOR_FROM_SHORTCODE = {
    "W": Color.WHITE,
    "G": Color.GREEN,
    "O": Color.ORANGE,
    "R": Color.RED,
    "B": Color.BLUE,
    "Y": Color.YELLOW,

    "w": Color.WHITE,
    "g": Color.GREEN,
    "o": Color.ORANGE,
    "r": Color.RED,
    "b": Color.BLUE,
    "y": Color.YELLOW
}
