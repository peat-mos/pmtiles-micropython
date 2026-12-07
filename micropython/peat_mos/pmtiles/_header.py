import struct

from peat_mos.pmtiles import _spec
from peat_mos.pmtiles._errors import Error

_LITTLE_ENDIAN_NO_PADDING = "<"
_MAGIC_NUMBER = f"{len(_spec.MAGIC_NUMBER)}s"
_U8, _I32, _U64 = "B", "i", "Q"
_HEADER_FORMAT = (
    _LITTLE_ENDIAN_NO_PADDING
    + _MAGIC_NUMBER
    + _U8
    + _U64 * 11
    + _U8 * 6
    + _I32 * 4
    + _U8
    + _I32 * 2
)


class HeaderError(Error): ...


class HeaderTooShortError(HeaderError):
    def __init__(self, length: int) -> None:
        super().__init__(f"header is {length} bytes, expected {_spec.HEADER_LENGTH}")
        self.length = length


class InvalidMagicNumberError(HeaderError):
    def __init__(self, found: bytes) -> None:
        super().__init__(f"invalid magic number {found!r}")
        self.found = found


class UnsupportedVersionError(HeaderError):
    def __init__(self, version: int) -> None:
        super().__init__(f"unsupported version {version}")
        self.version = version


class InvalidClusteredValueError(HeaderError):
    def __init__(self, clustered: int) -> None:
        super().__init__(f"invalid clustered value {clustered}")
        self.clustered = clustered


class InvalidInternalCompressionError(HeaderError):
    def __init__(self, compression: int) -> None:
        super().__init__(f"invalid internal compression {compression}")
        self.compression = compression


class InvalidTileCompressionError(HeaderError):
    def __init__(self, compression: int) -> None:
        super().__init__(f"invalid tile compression {compression}")
        self.compression = compression


class InvalidTileTypeError(HeaderError):
    def __init__(self, tile_type: int) -> None:
        super().__init__(f"invalid tile type {tile_type}")
        self.tile_type = tile_type


class MaxZoomBelowMinZoomError(HeaderError):
    def __init__(self, min_zoom: int, max_zoom: int) -> None:
        super().__init__(f"max zoom {max_zoom} is below min zoom {min_zoom}")
        self.min_zoom = min_zoom
        self.max_zoom = max_zoom


class RootDirectoryOutsideInitialBytesError(HeaderError):
    def __init__(self, root_directory_end: int) -> None:
        super().__init__(
            f"root directory ends at byte {root_directory_end}, "
            f"past {_spec.MAX_INITIAL_BYTES}"
        )
        self.root_directory_end = root_directory_end


def decode_header(buffer: memoryview) -> _spec.Header:
    if len(buffer) < _spec.HEADER_LENGTH:
        raise HeaderTooShortError(len(buffer))

    # The MicroPython stubs type unpack_from's buffer with a bare `array`,
    # which strict pyright reports as partially unknown.
    (
        magic_number,
        version,
        root_directory_offset,
        root_directory_length,
        metadata_offset,
        metadata_length,
        leaf_directories_offset,
        leaf_directories_length,
        tile_data_offset,
        tile_data_length,
        number_of_addressed_tiles,
        number_of_tile_entries,
        number_of_tile_contents,
        clustered,
        internal_compression,
        tile_compression,
        tile_type,
        min_zoom,
        max_zoom,
        min_longitude_e7,
        min_latitude_e7,
        max_longitude_e7,
        max_latitude_e7,
        center_zoom,
        center_longitude_e7,
        center_latitude_e7,
    ) = struct.unpack_from(_HEADER_FORMAT, buffer)  # pyright: ignore[reportUnknownMemberType]

    if magic_number != _spec.MAGIC_NUMBER:
        raise InvalidMagicNumberError(magic_number)
    if version != _spec.VERSION:
        raise UnsupportedVersionError(version)
    if clustered not in (0, 1):
        raise InvalidClusteredValueError(clustered)
    if internal_compression not in _spec.COMPRESSION_NAMES:
        raise InvalidInternalCompressionError(internal_compression)
    if tile_compression not in _spec.COMPRESSION_NAMES:
        raise InvalidTileCompressionError(tile_compression)
    if tile_type not in _spec.TILE_TYPE_NAMES:
        raise InvalidTileTypeError(tile_type)
    if max_zoom < min_zoom:
        raise MaxZoomBelowMinZoomError(min_zoom, max_zoom)
    root_directory_end = root_directory_offset + root_directory_length
    if root_directory_end > _spec.MAX_INITIAL_BYTES:
        raise RootDirectoryOutsideInitialBytesError(root_directory_end)

    return _spec.Header(
        version=version,
        root_directory_offset=root_directory_offset,
        root_directory_length=root_directory_length,
        metadata_offset=metadata_offset,
        metadata_length=metadata_length,
        leaf_directories_offset=leaf_directories_offset,
        leaf_directories_length=leaf_directories_length,
        tile_data_offset=tile_data_offset,
        tile_data_length=tile_data_length,
        number_of_addressed_tiles=number_of_addressed_tiles,
        number_of_tile_entries=number_of_tile_entries,
        number_of_tile_contents=number_of_tile_contents,
        clustered=clustered == 1,
        internal_compression=internal_compression,
        tile_compression=tile_compression,
        tile_type=tile_type,
        min_zoom=min_zoom,
        max_zoom=max_zoom,
        min_position=_decode_position(min_longitude_e7, min_latitude_e7),
        max_position=_decode_position(max_longitude_e7, max_latitude_e7),
        center_zoom=center_zoom,
        center_position=_decode_position(center_longitude_e7, center_latitude_e7),
    )


def _decode_position(longitude_e7: int, latitude_e7: int) -> _spec.Position:
    return _spec.Position(
        longitude_e7 / _spec.POSITION_SCALE, latitude_e7 / _spec.POSITION_SCALE
    )
