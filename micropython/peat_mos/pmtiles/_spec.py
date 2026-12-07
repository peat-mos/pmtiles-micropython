"""Constants and data types defined by the PMTiles spec.

https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md
"""

# Section 2
MAX_INITIAL_BYTES = 16_384  # header + root directory must fit in the first 16 KiB


# Section 3
HEADER_LENGTH = 127
MAGIC_NUMBER = b"PMTiles"
VERSION = 3
POSITION_SCALE = 10_000_000


class TileType:
    UNKNOWN = 0x00
    MVT = 0x01
    PNG = 0x02
    JPEG = 0x03
    WEBP = 0x04
    AVIF = 0x05
    MLT = 0x06  # MapLibre Vector Tile


TILE_TYPE_NAMES = {
    TileType.UNKNOWN: "UNKNOWN",
    TileType.MVT: "MVT",
    TileType.PNG: "PNG",
    TileType.JPEG: "JPEG",
    TileType.WEBP: "WEBP",
    TileType.AVIF: "AVIF",
    TileType.MLT: "MLT",
}


class Compression:
    UNKNOWN = 0x00
    NONE = 0x01
    GZIP = 0x02
    BROTLI = 0x03
    ZSTD = 0x04


COMPRESSION_NAMES = {
    Compression.UNKNOWN: "UNKNOWN",
    Compression.NONE: "NONE",
    Compression.GZIP: "GZIP",
    Compression.BROTLI: "BROTLI",
    Compression.ZSTD: "ZSTD",
}


class Position:
    def __init__(self, longitude: float, latitude: float) -> None:
        self.longitude = longitude
        self.latitude = latitude


class Header:
    def __init__(
        self,
        *,
        version: int,
        root_directory_offset: int,
        root_directory_length: int,
        metadata_offset: int,
        metadata_length: int,
        leaf_directories_offset: int,
        leaf_directories_length: int,
        tile_data_offset: int,
        tile_data_length: int,
        number_of_addressed_tiles: int,
        number_of_tile_entries: int,
        number_of_tile_contents: int,
        clustered: bool,
        internal_compression: int,
        tile_compression: int,
        tile_type: int,
        min_zoom: int,
        max_zoom: int,
        min_position: Position,
        max_position: Position,
        center_zoom: int,
        center_position: Position,
    ) -> None:
        self.version = version
        self.root_directory_offset = root_directory_offset
        self.root_directory_length = root_directory_length
        self.metadata_offset = metadata_offset
        self.metadata_length = metadata_length
        self.leaf_directories_offset = leaf_directories_offset
        self.leaf_directories_length = leaf_directories_length
        self.tile_data_offset = tile_data_offset
        self.tile_data_length = tile_data_length
        self.number_of_addressed_tiles = number_of_addressed_tiles  # 0 = unknown
        self.number_of_tile_entries = number_of_tile_entries  # 0 = unknown
        self.number_of_tile_contents = number_of_tile_contents  # 0 = unknown
        self.clustered = clustered
        self.internal_compression = internal_compression
        self.tile_compression = tile_compression
        self.tile_type = tile_type
        self.min_zoom = min_zoom
        self.max_zoom = max_zoom
        self.min_position = min_position
        self.max_position = max_position
        self.center_zoom = center_zoom
        self.center_position = center_position


# Section 4
MAX_ROOT_DIRECTORY_LENGTH = 16_257


class DirectoryEntry:
    def __init__(self, tile_id: int, offset: int, length: int, run_length: int) -> None:
        self.tile_id = tile_id
        self.offset = offset
        self.length = length
        self.run_length = run_length
