import sys
import unittest

from peat_mos.pmtiles import _header, _spec


class _Case:
    def __init__(
        self, buffer: bytes, expected: "_spec.Header | _header.HeaderError"
    ) -> None:
        self.buffer = buffer
        self.expected = expected


CASES = [
    (
        "valid_header",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c6573037f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01020201000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_spec.Header(
                version=3,
                root_directory_offset=127,
                root_directory_length=10,
                metadata_offset=200,
                metadata_length=0,
                leaf_directories_offset=300,
                leaf_directories_length=0,
                tile_data_offset=400,
                tile_data_length=100,
                number_of_addressed_tiles=1,
                number_of_tile_entries=1,
                number_of_tile_contents=1,
                clustered=True,
                internal_compression=_spec.Compression.GZIP,
                tile_compression=_spec.Compression.GZIP,
                tile_type=_spec.TileType.MVT,
                min_zoom=0,
                max_zoom=5,
                min_position=_spec.Position(longitude=0.0, latitude=0.0),
                max_position=_spec.Position(longitude=0.0, latitude=0.0),
                center_zoom=0,
                center_position=_spec.Position(longitude=0.0, latitude=0.0),
            ),
        ),
    ),
    (
        "unsupported_version",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c6573637f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01020201000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.UnsupportedVersionError(99),
        ),
    ),
    (
        "max_zoom_below_min_zoom",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c6573037f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01020201050300000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.MaxZoomBelowMinZoomError(min_zoom=5, max_zoom=3),
        ),
    ),
    (
        "root_directory_outside_initial_bytes",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c657303fc3f000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01020201000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.RootDirectoryOutsideInitialBytesError(
                root_directory_end=16390
            ),
        ),
    ),
    (
        "invalid_magic_number",
        _Case(
            buffer=bytes.fromhex(
                "57524f4e472121037f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01020201000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.InvalidMagicNumberError(found=b"WRONG!!"),
        ),
    ),
    (
        "invalid_clustered_value",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c6573037f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "02020201000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.InvalidClusteredValueError(2),
        ),
    ),
    (
        "invalid_internal_compression",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c6573037f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01630201000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.InvalidInternalCompressionError(99),
        ),
    ),
    (
        "invalid_tile_compression",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c6573037f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01026301000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.InvalidTileCompressionError(99),
        ),
    ),
    (
        "invalid_tile_type",
        _Case(
            buffer=bytes.fromhex(
                "504d54696c6573037f00000000000000"
                "0a00000000000000c800000000000000"
                "00000000000000002c01000000000000"
                "00000000000000009001000000000000"
                "64000000000000000100000000000000"
                "01000000000000000100000000000000"
                "01020263000500000000000000000000"
                "000000000000000000000000000000"
            ),
            expected=_header.InvalidTileTypeError(99),
        ),
    ),
    (
        "header_too_short",
        _Case(buffer=b"\x00" * 10, expected=_header.HeaderTooShortError(length=10)),
    ),
]


class TestDecodeHeader(unittest.TestCase):
    def test_decode_header(self) -> None:
        for case_id, case in CASES:
            with self.subTest(case_id):
                if isinstance(case.expected, _header.HeaderError):
                    with self.assertRaises(type(case.expected)) as cm:
                        _header.decode_header(memoryview(case.buffer))
                    error = cm.exception
                    expected = case.expected
                    if isinstance(expected, _header.HeaderTooShortError):
                        self.assertEqual(error.length, expected.length)
                    elif isinstance(expected, _header.UnsupportedVersionError):
                        self.assertEqual(error.version, expected.version)
                    elif isinstance(expected, _header.MaxZoomBelowMinZoomError):
                        self.assertEqual(error.min_zoom, expected.min_zoom)
                        self.assertEqual(error.max_zoom, expected.max_zoom)
                    elif isinstance(
                        expected, _header.RootDirectoryOutsideInitialBytesError
                    ):
                        self.assertEqual(
                            error.root_directory_end, expected.root_directory_end
                        )
                    elif isinstance(expected, _header.InvalidMagicNumberError):
                        self.assertEqual(error.found, expected.found)
                    elif isinstance(expected, _header.InvalidClusteredValueError):
                        self.assertEqual(error.clustered, expected.clustered)
                    elif isinstance(
                        expected,
                        (
                            _header.InvalidInternalCompressionError,
                            _header.InvalidTileCompressionError,
                        ),
                    ):
                        self.assertEqual(error.compression, expected.compression)
                    elif isinstance(expected, _header.InvalidTileTypeError):
                        self.assertEqual(error.tile_type, expected.tile_type)
                    else:
                        self.fail(f"no field checks for {type(expected).__name__}")
                else:
                    header = _header.decode_header(memoryview(case.buffer))
                    expected = case.expected
                    self.assertEqual(header.version, expected.version)
                    self.assertEqual(
                        header.root_directory_offset, expected.root_directory_offset
                    )
                    self.assertEqual(
                        header.root_directory_length, expected.root_directory_length
                    )
                    self.assertEqual(header.metadata_offset, expected.metadata_offset)
                    self.assertEqual(header.metadata_length, expected.metadata_length)
                    self.assertEqual(
                        header.leaf_directories_offset, expected.leaf_directories_offset
                    )
                    self.assertEqual(
                        header.leaf_directories_length, expected.leaf_directories_length
                    )
                    self.assertEqual(header.tile_data_offset, expected.tile_data_offset)
                    self.assertEqual(header.tile_data_length, expected.tile_data_length)
                    self.assertEqual(
                        header.number_of_addressed_tiles,
                        expected.number_of_addressed_tiles,
                    )
                    self.assertEqual(
                        header.number_of_tile_entries, expected.number_of_tile_entries
                    )
                    self.assertEqual(
                        header.number_of_tile_contents, expected.number_of_tile_contents
                    )
                    self.assertEqual(header.clustered, expected.clustered)
                    self.assertEqual(
                        header.internal_compression, expected.internal_compression
                    )
                    self.assertEqual(header.tile_compression, expected.tile_compression)
                    self.assertEqual(header.tile_type, expected.tile_type)
                    self.assertEqual(header.min_zoom, expected.min_zoom)
                    self.assertEqual(header.max_zoom, expected.max_zoom)
                    self.assertEqual(
                        header.min_position.longitude, expected.min_position.longitude
                    )
                    self.assertEqual(
                        header.min_position.latitude, expected.min_position.latitude
                    )
                    self.assertEqual(
                        header.max_position.longitude, expected.max_position.longitude
                    )
                    self.assertEqual(
                        header.max_position.latitude, expected.max_position.latitude
                    )
                    self.assertEqual(header.center_zoom, expected.center_zoom)
                    self.assertEqual(
                        header.center_position.longitude,
                        expected.center_position.longitude,
                    )
                    self.assertEqual(
                        header.center_position.latitude,
                        expected.center_position.latitude,
                    )


if __name__ == "__main__":
    result = unittest.main()
    sys.exit(0 if result.wasSuccessful() else 1)
