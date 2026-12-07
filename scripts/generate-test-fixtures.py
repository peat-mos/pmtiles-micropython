import gzip
import io
import pathlib

import pmtiles.tile
import pmtiles.writer

fixtures_directory = (
    pathlib.Path(__file__).resolve().parent.parent
    / "micropython"
    / "tests"
    / "integration"
    / "fixtures"
)
fixtures_directory.mkdir(parents=True, exist_ok=True)

buffer = io.BytesIO()
reference_writer = pmtiles.writer.Writer(buffer)
reference_writer.write_tile(  # pyright: ignore[reportUnknownMemberType]
    pmtiles.tile.zxy_to_tileid(0, 0, 0),
    gzip.compress(b"hello pmtiles gzip integration test", mtime=0),
)
reference_writer.finalize(  # pyright: ignore[reportUnknownMemberType]
    {
        "tile_type": pmtiles.tile.TileType.UNKNOWN,
        "tile_compression": pmtiles.tile.Compression.GZIP,
    },
    {},
)
(fixtures_directory / "gzip_directory_and_tile.pmtiles").write_bytes(buffer.getvalue())

buffer = io.BytesIO()
reference_writer = pmtiles.writer.Writer(buffer)
for i in range(3):
    reference_writer.write_tile(i, f"tile-{i}".encode())  # pyright: ignore[reportUnknownMemberType]
reference_writer.finalize(  # pyright: ignore[reportUnknownMemberType]
    {
        "tile_type": pmtiles.tile.TileType.UNKNOWN,
        "tile_compression": pmtiles.tile.Compression.NONE,
    },
    {},
)
(fixtures_directory / "gzip_root_directory.pmtiles").write_bytes(buffer.getvalue())

tiles_per_row = 2**12
buffer = io.BytesIO()
reference_writer = pmtiles.writer.Writer(buffer)
for i in range(25_000):
    x, y = i % tiles_per_row, (i // tiles_per_row) % tiles_per_row
    reference_writer.write_tile(  # pyright: ignore[reportUnknownMemberType]
        pmtiles.tile.zxy_to_tileid(12, x, y), f"tile-{i}".encode()
    )
reference_writer.finalize(  # pyright: ignore[reportUnknownMemberType]
    {
        "tile_type": pmtiles.tile.TileType.UNKNOWN,
        "tile_compression": pmtiles.tile.Compression.NONE,
    },
    {},
)
(fixtures_directory / "leaf_directories.pmtiles").write_bytes(buffer.getvalue())
