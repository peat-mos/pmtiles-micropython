from peat_mos.pmtiles import _compression, _directory, _header, _spec, _tile_coordinate
from peat_mos.pmtiles._errors import Error

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterator
    from typing import BinaryIO

DEFAULT_MAX_DIRECTORY_DEPTH = 4
_SEEK_END = 2
_READ_CHUNK_SIZE = 1024


class ReaderError(Error): ...


class InvalidHeaderError(ReaderError):
    def __init__(self, cause: "BaseException | None" = None) -> None:
        super().__init__("invalid header", cause)


class InvalidRootDirectoryError(ReaderError):
    def __init__(self, cause: "BaseException | None" = None) -> None:
        super().__init__("invalid root directory", cause)


class InvalidChildDirectoryError(ReaderError):
    def __init__(
        self,
        offset_from_leaf_directories: int,
        length: int,
        cause: "BaseException | None" = None,
    ) -> None:
        super().__init__(
            f"invalid leaf directory of {length} bytes at offset "
            f"{offset_from_leaf_directories} in the leaf directories section",
            cause,
        )
        self.offset_from_leaf_directories = offset_from_leaf_directories
        self.length = length


class TileDataReadError(ReaderError):
    def __init__(
        self,
        offset_from_tile_data: int,
        length: int,
        cause: "BaseException | None" = None,
    ) -> None:
        super().__init__(
            f"could not read {length} bytes of tile data at offset "
            f"{offset_from_tile_data} in the tile data section",
            cause,
        )
        self.offset_from_tile_data = offset_from_tile_data
        self.length = length


class InvalidTileCoordinateError(ReaderError):
    def __init__(self, z: int, x: int, y: int) -> None:
        super().__init__(f"invalid tile coordinate {z}/{x}/{y}")
        self.z = z
        self.x = x
        self.y = y


class DirectoryDepthExceededError(ReaderError):
    def __init__(self, max_directory_depth: int) -> None:
        super().__init__(
            f"directories are nested deeper than {max_directory_depth} levels"
        )
        self.max_directory_depth = max_directory_depth


class FileReadError(ReaderError):
    def __init__(
        self, offset: int, length: int, cause: "BaseException | None" = None
    ) -> None:
        super().__init__(f"could not read {length} bytes at offset {offset}", cause)
        self.offset = offset
        self.length = length


class _ShortReadError(ReaderError):
    def __init__(self, offset: int, requested: int, received: int) -> None:
        super().__init__(
            f"short read at offset {offset}: "
            f"requested {requested} bytes, received {received}"
        )
        self.offset = offset
        self.requested = requested
        self.received = received


class _ReadFailedError(ReaderError):
    def __init__(
        self, offset: int, length: int, cause: "BaseException | None" = None
    ) -> None:
        super().__init__(f"reading {length} bytes at offset {offset} failed", cause)
        self.offset = offset
        self.length = length


class Archive:
    def __init__(self, header: _spec.Header, max_directory_depth: int) -> None:
        self.header = header
        self.max_directory_depth = max_directory_depth


def _iter_range_exact(file: "BinaryIO", offset: int, length: int) -> "Iterator[bytes]":
    pos, end = offset, offset + length
    # Fail before yielding any bytes, so callers never see a partial range.
    try:
        file_size = file.seek(0, _SEEK_END)
    except OSError as error:
        raise _ReadFailedError(offset, length, cause=error)
    if end > file_size:
        raise _ShortReadError(offset, length, max(0, file_size - offset))
    while pos < end:
        try:
            # The caller may read the same file between chunks.
            file.seek(pos)
            chunk = file.read(min(_READ_CHUNK_SIZE, end - pos))
        except OSError as error:
            raise _ReadFailedError(offset, length, cause=error)
        if not chunk:
            raise _ShortReadError(offset, length, pos - offset)
        pos += len(chunk)
        yield chunk


def _iter_tile_data(
    file: "BinaryIO", tile_offset: int, entry: _spec.DirectoryEntry
) -> "Iterator[bytes]":
    try:
        yield from _iter_range_exact(file, tile_offset, entry.length)
    except _ShortReadError as error:
        raise TileDataReadError(entry.offset, entry.length, cause=error)
    except _ReadFailedError as error:
        raise FileReadError(tile_offset, entry.length, cause=error)


def read_tile(
    file: "BinaryIO", archive: Archive, z: int, x: int, y: int
) -> "Iterator[bytes] | None":
    if not _tile_coordinate.is_valid_tile_coordinate(z, x, y):
        raise InvalidTileCoordinateError(z, x, y)
    tile_id = _tile_coordinate.tile_coordinate_to_tile_id(z, x, y)

    header = archive.header
    offset, length = header.root_directory_offset, header.root_directory_length
    parent = None
    for _ in range(archive.max_directory_depth):
        try:
            chunks = _compression.decompress(
                _iter_range_exact(file, offset, length), header.internal_compression
            )
            entry = _directory.search_directory(chunks, tile_id)
            if header.internal_compression != _spec.Compression.NONE:
                # Compressed streams can only be verified once read to the end.
                for _chunk in chunks:
                    pass
        except (
            _ShortReadError,
            _compression.DecompressionFailedError,
            _directory.DirectoryError,
        ) as error:
            if parent is None:
                raise InvalidRootDirectoryError(cause=error)
            raise InvalidChildDirectoryError(parent.offset, parent.length, cause=error)
        except _ReadFailedError as error:
            raise FileReadError(offset, length, cause=error)

        if entry is None:
            return None
        if entry.run_length > 0:
            return _iter_tile_data(file, header.tile_data_offset + entry.offset, entry)

        parent = entry
        offset = header.leaf_directories_offset + entry.offset
        length = entry.length

    raise DirectoryDepthExceededError(archive.max_directory_depth)


def open_archive(
    file: "BinaryIO", max_directory_depth: int = DEFAULT_MAX_DIRECTORY_DEPTH
) -> Archive:
    try:
        file.seek(0)
        header_buffer = memoryview(file.read(_spec.HEADER_LENGTH))
    except OSError as error:
        raise FileReadError(0, _spec.HEADER_LENGTH, cause=error)

    try:
        header = _header.decode_header(header_buffer)
    except _header.UnsupportedVersionError:
        raise
    except _header.HeaderError as error:
        raise InvalidHeaderError(cause=error)

    return Archive(header=header, max_directory_depth=max_directory_depth)
