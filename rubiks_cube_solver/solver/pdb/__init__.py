from pathlib import Path


class Database:
    def __init__(self, file_path, max_size=None):
        self.file_path = file_path
        self.data = NibbleArray(file_path=file_path, size=max_size)

    def get(self, cube: tuple[int, ...]) -> int:
        return self.data.get(self.get_database_index(cube))

    def get_database_index(self, cube: tuple[int, ...]) -> int:
        pass

    def save(self):
        self.file_path.write_bytes(self.data.data)


class NibbleArray:
    def __init__(self, size=None, default_val=0xF, file_path=None):
        if default_val > 0xF:
            raise ValueError("Default value must fit in 4 bits (0-15).")

        if file_path is not None:
            self._initialize_from_file(file_path, size)
        elif size is not None:
            self.size = size
            self.data = bytearray((default_val << 4 | default_val) for _ in range((size + 1) // 2))
        else:
            raise ValueError("Either 'size' or 'file_path' must be provided.")

    def _initialize_from_file(self, file_path: Path, size=None):
        if not file_path.exists():
            # raise FileNotFoundError(f"File '{file_path}' does not exist.")
            file_path.touch()

        file_data = file_path.read_bytes()
        extra_size = 0 if size is None else size

        self.size = len(file_data) * 2 + extra_size
        self.data = bytearray(file_data) + bytearray(extra_size)

    def get(self, pos):
        if pos >= self.size:
            raise IndexError(f"Index out of range: {pos}")

        byte_index = pos // 2
        if pos % 2 == 0:
            return self.data[byte_index] >> 4
        else:
            return self.data[byte_index] & 0x0F

    def set(self, pos, val):
        if pos >= self.size:
            raise IndexError("Index out of range.")
        if val > 0xF:
            raise ValueError("Value must fit in 4 bits (0-15).")

        byte_index = pos // 2
        if pos % 2 == 0:
            self.data[byte_index] = (val << 4) | (self.data[byte_index] & 0x0F)
        else:
            self.data[byte_index] = (self.data[byte_index] & 0xF0) | val

    def inflate(self):
        result = []
        for i in range(self.size):
            result.append(self.get(i))
        return result

    def reset(self, default_val=0xF):
        if default_val > 0xF:
            raise ValueError("Default value must fit in 4 bits (0-15).")

        fill_byte = (default_val << 4) | default_val
        self.data[:] = bytearray((fill_byte for _ in range(len(self.data))))
