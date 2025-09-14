from pydantic import BaseModel, RootModel, model_validator

from .enums import MoveType, STRING_TO_CUBE_FACE


class CubeFaceModel(RootModel[int]):
    @model_validator(mode="before")
    def to_int_converter(cls, data):
        if data in STRING_TO_CUBE_FACE:
            return STRING_TO_CUBE_FACE[data]
        if not 0 <= data < 6:
            raise ValueError("A cube face must be in range(0, 6)!")
        return data


class Move(BaseModel):
    from_face: CubeFaceModel
    from_type: MoveType
    from_index: int

    to_face: CubeFaceModel
    to_type: MoveType
    to_index: int

    reverse: bool = False


class RotateFace(BaseModel):
    face: CubeFaceModel
    clockwise: bool


class MoveReferences(RootModel):
    root: str


class Moves(BaseModel, extra="forbid"):
    moves: dict[str, list[Move | RotateFace]]
    groups: dict[str, list[str]]
    move_mappings: dict[str, dict[str, str]]
