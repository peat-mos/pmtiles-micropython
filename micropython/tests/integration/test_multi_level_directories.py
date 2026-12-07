import io
import sys
import unittest

import peat_mos.pmtiles
from peat_mos.pmtiles import _directory

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable

    from peat_mos.pmtiles import _spec

FIXTURES_DIRECTORY = __file__.rsplit("/", 1)[0] + "/fixtures"

LEAF_DIRECTORY_TILE_CASES = [
    ("first_tile_in_archive", (12, 0, 0), b"tile-0"),
    ("last_tile_in_archive", (12, 423, 6), b"tile-24999"),
]


def read_leaf_directories_fixture() -> io.BytesIO:
    with open(FIXTURES_DIRECTORY + "/leaf_directories.pmtiles", "rb") as fixture:  # pyright: ignore[reportUnknownVariableType]
        return io.BytesIO(fixture.read())  # pyright: ignore[reportUnknownArgumentType]


class TestMultiLevelDirectories(unittest.TestCase):
    def test_reads_tiles_through_multi_level_directories(self) -> None:
        archive = peat_mos.pmtiles.PMTiles(read_leaf_directories_fixture())  # pyright: ignore[reportArgumentType]

        search_directory = _directory.search_directory
        search_directory_calls = 0

        def counting_search_directory(
            chunks: "Iterable[bytes]", tile_id: int
        ) -> "_spec.DirectoryEntry | None":
            nonlocal search_directory_calls
            search_directory_calls += 1
            return search_directory(chunks, tile_id)

        _directory.search_directory = counting_search_directory
        try:
            for case_id, (z, x, y), expected in LEAF_DIRECTORY_TILE_CASES:
                with self.subTest(case_id):
                    search_directory_calls = 0
                    tile = archive.get_tile(z, x, y)
                    self.assertEqual(search_directory_calls, 2)
                    assert tile is not None
                    self.assertEqual(b"".join(tile), expected)
        finally:
            _directory.search_directory = search_directory

    def test_get_tile_raises_when_max_directory_depth_is_too_shallow(self) -> None:
        archive = peat_mos.pmtiles.PMTiles(
            read_leaf_directories_fixture(),  # pyright: ignore[reportArgumentType]
            max_directory_depth=1,
        )

        with self.assertRaises(peat_mos.pmtiles.PMTilesInvalidArchiveError):
            archive.get_tile(12, 0, 0)


if __name__ == "__main__":
    result = unittest.main()
    sys.exit(0 if result.wasSuccessful() else 1)
