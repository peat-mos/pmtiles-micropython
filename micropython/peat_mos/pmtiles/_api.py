from peat_mos.pmtiles import _reader as reader
from peat_mos.pmtiles import _spec
from peat_mos.pmtiles._compression import UnsupportedCompressionError
from peat_mos.pmtiles._errors import Error
from peat_mos.pmtiles._header import UnsupportedVersionError

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterator
    from typing import BinaryIO


class InvalidArchiveError(Error): ...


class UnsupportedArchiveError(Error): ...


class InvalidTileCoordinateError(Error): ...


class ArchiveReadError(Error): ...


class PMTiles:
    """Not thread-safe: give each thread its own instance and its own open file."""

    def __init__(
        self,
        file: "BinaryIO",
        max_directory_depth: int = reader.DEFAULT_MAX_DIRECTORY_DEPTH,
    ) -> None:
        self._file = file
        try:
            self._archive = reader.open_archive(file, max_directory_depth)
        except reader.InvalidHeaderError as error:
            raise InvalidArchiveError(f"invalid header: {error}", cause=error)
        except UnsupportedVersionError as error:
            raise UnsupportedArchiveError(
                f"unsupported PMTiles version: {error.version}", cause=error
            )
        except reader.FileReadError as error:
            raise ArchiveReadError(f"could not read the file: {error}", cause=error)

    @property
    def header(self) -> _spec.Header:
        return self._archive.header

    def get_tile(self, z: int, x: int, y: int) -> "Iterator[bytes] | None":
        tile_name = f"{z}/{x}/{y}"
        try:
            tile = reader.read_tile(self._file, self._archive, z, x, y)
        except reader.InvalidTileCoordinateError as error:
            raise InvalidTileCoordinateError(
                f"tile {tile_name} does not exist", cause=error
            )
        except reader.InvalidRootDirectoryError as error:
            raise InvalidArchiveError(f"invalid root directory: {error}", cause=error)
        except reader.InvalidChildDirectoryError as error:
            raise InvalidArchiveError(
                f"invalid directory for tile {tile_name}: {error}", cause=error
            )
        except reader.DirectoryDepthExceededError as error:
            raise InvalidArchiveError(
                f"directories for tile {tile_name} are nested deeper than "
                f"{error.max_directory_depth} levels",
                cause=error,
            )
        except UnsupportedCompressionError as error:
            name = _spec.COMPRESSION_NAMES[error.compression].lower()
            raise UnsupportedArchiveError(
                f"unsupported compression: {name}", cause=error
            )
        except reader.FileReadError as error:
            raise ArchiveReadError(
                f"could not read the file for tile {tile_name}: {error}", cause=error
            )
        if tile is None:
            return None
        return _iter_tile(tile, tile_name)


def _iter_tile(chunks: "Iterator[bytes]", tile_name: str) -> "Iterator[bytes]":
    try:
        yield from chunks
    except reader.TileDataReadError as error:
        raise InvalidArchiveError(
            f"could not read tile {tile_name}: {error}", cause=error
        )
    except reader.FileReadError as error:
        raise ArchiveReadError(
            f"could not read the file for tile {tile_name}: {error}", cause=error
        )
