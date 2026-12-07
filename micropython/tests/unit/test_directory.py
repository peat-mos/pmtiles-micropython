import sys
import unittest

from peat_mos.pmtiles import _directory, _spec, _varint


def _encode_varint(value: int) -> bytes:
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _encode_directory(entries: "tuple[_spec.DirectoryEntry, ...]") -> bytes:
    tile_id_deltas: list[int] = []
    run_lengths: list[int] = []
    lengths: list[int] = []
    encoded_offsets: list[int] = []

    for index, entry in enumerate(entries):
        if index == 0:
            tile_id_deltas.append(entry.tile_id)
            encoded_offsets.append(entry.offset + 1)
        else:
            prior = entries[index - 1]
            tile_id_deltas.append(entry.tile_id - prior.tile_id)
            is_contiguous = entry.offset == prior.offset + prior.length
            encoded_offsets.append(0 if is_contiguous else entry.offset + 1)
        run_lengths.append(entry.run_length)
        lengths.append(entry.length)

    columns = (tile_id_deltas, run_lengths, lengths, encoded_offsets)
    values = [len(entries)]
    for column in columns:
        values.extend(column)
    return b"".join(_encode_varint(v) for v in values)


class _Case:
    def __init__(
        self,
        directory: "tuple[_spec.DirectoryEntry, ...] | bytes",
        tile_id: int,
        expected: "_spec.DirectoryEntry | None | _directory.DirectoryError",
    ) -> None:
        self.directory = directory
        self.tile_id = tile_id
        self.expected = expected


CASES = [
    (
        "single_entry",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=50, length=100, run_length=1),
            ),
            tile_id=5,
            expected=_spec.DirectoryEntry(
                tile_id=5, offset=50, length=100, run_length=1
            ),
        ),
    ),
    (
        "contiguous_offset_follows_prior_entry",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=50, length=100, run_length=1),
                _spec.DirectoryEntry(tile_id=8, offset=150, length=50, run_length=2),
            ),
            tile_id=8,
            expected=_spec.DirectoryEntry(
                tile_id=8, offset=150, length=50, run_length=2
            ),
        ),
    ),
    (
        "empty_directory",
        _Case(directory=(), tile_id=0, expected=_directory.EmptyDirectoryError()),
    ),
    (
        "zero_length_entry",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=50, length=0, run_length=1),
            ),
            tile_id=5,
            expected=_directory.ZeroLengthDirectoryEntryError(),
        ),
    ),
    (
        "contiguous_offset_on_first_entry",
        _Case(
            directory=b"".join(_encode_varint(v) for v in (1, 5, 1, 100, 0)),
            tile_id=5,
            expected=_directory.ContiguousOffsetOnFirstDirectoryEntryError(),
        ),
    ),
    (
        "entry_count_without_entries",
        _Case(
            directory=_encode_varint(1),
            tile_id=0,
            expected=_directory.MalformedDirectoryError(StopIteration()),
        ),
    ),
    (
        "corrupt_varint_in_directory",
        _Case(
            directory=_encode_varint(1) + b"\x80",
            tile_id=0,
            expected=_directory.MalformedDirectoryError(
                _varint.UnterminatedVarintError(at_index=2)
            ),
        ),
    ),
    (
        "single_entry_matches_start_of_run",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
            ),
            tile_id=5,
            expected=_spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
        ),
    ),
    (
        "single_entry_matches_end_of_run",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
            ),
            tile_id=7,
            expected=_spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
        ),
    ),
    (
        "single_entry_tile_id_past_end_of_run_returns_none",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
            ),
            tile_id=8,
            expected=None,
        ),
    ),
    (
        "single_entry_tile_id_before_start_returns_none",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
            ),
            tile_id=4,
            expected=None,
        ),
    ),
    (
        "leaf_entry_matches_at_its_own_tile_id",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=0),
            ),
            tile_id=5,
            expected=_spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=0),
        ),
    ),
    (
        "leaf_entry_matches_far_past_its_tile_id",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=0),
            ),
            tile_id=9999,
            expected=_spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=0),
        ),
    ),
    (
        "tile_id_at_start_of_second_entry_selects_second_entry",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=0, offset=0, length=10, run_length=3),
                _spec.DirectoryEntry(tile_id=10, offset=30, length=5, run_length=2),
            ),
            tile_id=10,
            expected=_spec.DirectoryEntry(
                tile_id=10, offset=30, length=5, run_length=2
            ),
        ),
    ),
    (
        "tile_id_in_gap_between_two_entries_returns_none",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=0, offset=0, length=10, run_length=3),
                _spec.DirectoryEntry(tile_id=10, offset=30, length=5, run_length=2),
            ),
            tile_id=9,
            expected=None,
        ),
    ),
    (
        "tile_id_before_first_entry_returns_none",
        _Case(
            directory=(
                _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
            ),
            tile_id=0,
            expected=None,
        ),
    ),
]


class TestSearchDirectory(unittest.TestCase):
    def test_search_directory(self) -> None:
        for case_id, case in CASES:
            with self.subTest(case_id):
                encoded = (
                    case.directory
                    if isinstance(case.directory, bytes)
                    else _encode_directory(case.directory)
                )
                if isinstance(case.expected, _directory.DirectoryError):
                    with self.assertRaises(type(case.expected)):
                        _directory.search_directory([encoded], case.tile_id)
                elif case.expected is None:
                    self.assertIsNone(
                        _directory.search_directory([encoded], case.tile_id)
                    )
                else:
                    entry = _directory.search_directory([encoded], case.tile_id)
                    assert entry is not None, "expected an entry, got None"
                    self.assertEqual(entry.tile_id, case.expected.tile_id)
                    self.assertEqual(entry.offset, case.expected.offset)
                    self.assertEqual(entry.length, case.expected.length)
                    self.assertEqual(entry.run_length, case.expected.run_length)


if __name__ == "__main__":
    result = unittest.main()
    sys.exit(0 if result.wasSuccessful() else 1)
