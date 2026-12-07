import io
import sys
import unittest

import deflate

import peat_mos.pmtiles

FIXTURES_DIRECTORY = __file__.rsplit("/", 1)[0] + "/fixtures"

TRUNCATED_GZIP_ROOT_DIRECTORY_CASES = [
    ("first_tile_in_archive", (0, 0, 0)),
    ("last_tile_in_archive", (1, 0, 1)),
    ("tile_not_in_archive", (1, 1, 1)),
]


class TestCompression(unittest.TestCase):
    def test_reads_tile_through_gzip_compressed_directory(self) -> None:
        raw_tile_content = b"hello pmtiles gzip integration test"
        with open(
            FIXTURES_DIRECTORY + "/gzip_directory_and_tile.pmtiles", "rb"
        ) as fixture:  # pyright: ignore[reportUnknownVariableType]
            buffer = io.BytesIO(fixture.read())  # pyright: ignore[reportUnknownArgumentType]

        archive = peat_mos.pmtiles.PMTiles(buffer)  # pyright: ignore[reportArgumentType]
        self.assertEqual(
            archive.header.internal_compression,
            peat_mos.pmtiles.PMTilesCompression.GZIP,
        )
        self.assertEqual(
            archive.header.tile_compression, peat_mos.pmtiles.PMTilesCompression.GZIP
        )

        tile = archive.get_tile(0, 0, 0)
        assert tile is not None
        self.assertEqual(
            deflate.DeflateIO(io.BytesIO(b"".join(tile)), deflate.GZIP).read(),  # pyright: ignore[reportArgumentType]
            raw_tile_content,
        )

    def test_rejects_truncated_gzip_root_directory(self) -> None:
        for case_id, (z, x, y) in TRUNCATED_GZIP_ROOT_DIRECTORY_CASES:
            with self.subTest(case_id):
                with open(
                    FIXTURES_DIRECTORY + "/gzip_root_directory.pmtiles", "rb"
                ) as fixture:  # pyright: ignore[reportUnknownVariableType]
                    data = bytearray(fixture.read())  # pyright: ignore[reportUnknownArgumentType]
                # Shorten the header's root directory length to cut off the 8-byte gzip trailer.
                root_length = int.from_bytes(data[16:24], "little")
                data[16:24] = (root_length - 8).to_bytes(8, "little")
                archive = peat_mos.pmtiles.PMTiles(io.BytesIO(bytes(data)))  # pyright: ignore[reportArgumentType]

                with self.assertRaises(peat_mos.pmtiles.PMTilesInvalidArchiveError):
                    archive.get_tile(z, x, y)


if __name__ == "__main__":
    result = unittest.main()
    sys.exit(0 if result.wasSuccessful() else 1)
