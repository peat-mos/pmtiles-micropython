import sys
import unittest

from peat_mos.pmtiles import _tile_coordinate


class _IsValidTileCoordinateCase:
    def __init__(self, z: int, x: int, y: int, expected: bool) -> None:
        self.z = z
        self.x = x
        self.y = y
        self.expected = expected


class _TileCoordinateToTileIdCase:
    def __init__(self, z: int, x: int, y: int, expected: int) -> None:
        self.z = z
        self.x = x
        self.y = y
        self.expected = expected


IS_VALID_TILE_COORDINATE_CASES = [
    (
        "only_tile_at_zoom_zero",
        _IsValidTileCoordinateCase(z=0, x=0, y=0, expected=True),
    ),
    (
        "negative_zoom_is_invalid",
        _IsValidTileCoordinateCase(z=-1, x=0, y=0, expected=False),
    ),
    ("top_left_corner_valid", _IsValidTileCoordinateCase(z=1, x=0, y=0, expected=True)),
    (
        "bottom_right_corner_valid",
        _IsValidTileCoordinateCase(z=1, x=1, y=1, expected=True),
    ),
    (
        "x_at_tiles_per_dimension_is_invalid",
        _IsValidTileCoordinateCase(z=1, x=2, y=0, expected=False),
    ),
    (
        "y_at_tiles_per_dimension_is_invalid",
        _IsValidTileCoordinateCase(z=1, x=0, y=2, expected=False),
    ),
    (
        "negative_x_is_invalid",
        _IsValidTileCoordinateCase(z=1, x=-1, y=0, expected=False),
    ),
    (
        "negative_y_is_invalid",
        _IsValidTileCoordinateCase(z=1, x=0, y=-1, expected=False),
    ),
    (
        "far_corner_at_higher_zoom_valid",
        _IsValidTileCoordinateCase(z=10, x=1023, y=1023, expected=True),
    ),
    (
        "x_just_past_bound_at_higher_zoom",
        _IsValidTileCoordinateCase(z=10, x=1024, y=0, expected=False),
    ),
]

TILE_COORDINATE_TO_TILE_ID_CASES = [
    # reference values from the PMTiles v3 spec
    ("root_tile", _TileCoordinateToTileIdCase(z=0, x=0, y=0, expected=0)),
    ("zoom_one_first_tile", _TileCoordinateToTileIdCase(z=1, x=0, y=0, expected=1)),
    ("zoom_one_second_tile", _TileCoordinateToTileIdCase(z=1, x=0, y=1, expected=2)),
    ("zoom_one_third_tile", _TileCoordinateToTileIdCase(z=1, x=1, y=1, expected=3)),
    ("zoom_one_last_tile", _TileCoordinateToTileIdCase(z=1, x=1, y=0, expected=4)),
    (
        "zoom_two_first_tile_follows_zoom_one_range",
        _TileCoordinateToTileIdCase(z=2, x=0, y=0, expected=5),
    ),
]


class TestTileCoordinate(unittest.TestCase):
    def test_is_valid_tile_coordinate(self) -> None:
        for case_id, case in IS_VALID_TILE_COORDINATE_CASES:
            with self.subTest(case_id):
                self.assertEqual(
                    _tile_coordinate.is_valid_tile_coordinate(case.z, case.x, case.y),
                    case.expected,
                )

    def test_tile_coordinate_to_tile_id(self) -> None:
        for case_id, case in TILE_COORDINATE_TO_TILE_ID_CASES:
            with self.subTest(case_id):
                self.assertEqual(
                    _tile_coordinate.tile_coordinate_to_tile_id(case.z, case.x, case.y),
                    case.expected,
                )


if __name__ == "__main__":
    result = unittest.main()
    sys.exit(0 if result.wasSuccessful() else 1)
