import sys
import unittest

from peat_mos.pmtiles import _varint

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable


class _Case:
    def __init__(
        self,
        chunks: "Iterable[bytes]",
        expected: "list[int] | _varint.VarintError",
    ) -> None:
        self.chunks = chunks
        self.expected = expected


CASES = [
    ("empty_input_yields_nothing", _Case(chunks=[], expected=[])),
    ("empty_chunk_yields_nothing", _Case(chunks=[b""], expected=[])),
    ("zero", _Case(chunks=[b"\x00"], expected=[0])),
    ("one_byte_min_continuation", _Case(chunks=[b"\x01"], expected=[1])),
    ("one_byte_max", _Case(chunks=[b"\x7f"], expected=[127])),
    ("two_byte_min", _Case(chunks=[b"\x80\x01"], expected=[128])),
    ("two_byte_mid", _Case(chunks=[b"\xac\x02"], expected=[300])),
    (
        "four_byte_u32_max",
        _Case(chunks=[b"\xff\xff\xff\xff\x0f"], expected=[2**32 - 1]),
    ),
    (
        "ten_byte_u64_max",
        _Case(
            chunks=[b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\x01"],
            expected=[2**64 - 1],
        ),
    ),
    (
        "reads_sequential_values",
        _Case(chunks=[b"\x00\xac\x02\x7f"], expected=[0, 300, 127]),
    ),
    (
        "varint_split_across_chunk_boundary",
        _Case(chunks=[b"\xac", b"\x02"], expected=[300]),
    ),
    (
        "empty_chunk_between_varints_is_skipped",
        _Case(chunks=[b"\x00", b"", b"\xac\x02"], expected=[0, 300]),
    ),
    (
        "unterminated_at_end_of_chunks",
        _Case(
            chunks=[b"\x80\x80\x80"],
            expected=_varint.UnterminatedVarintError(at_index=3),
        ),
    ),
    (
        "unterminated_split_across_chunks",
        _Case(
            chunks=[b"\x80", b"\x80"],
            expected=_varint.UnterminatedVarintError(at_index=2),
        ),
    ),
    (
        "overflow_on_tenth_byte_just_over",
        _Case(
            chunks=[b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\x02"],
            expected=_varint.VarintOverflowError(at_index=0),
        ),
    ),
    (
        "overflow_without_terminator",
        _Case(chunks=[b"\x80" * 11], expected=_varint.VarintOverflowError(at_index=0)),
    ),
    (
        "overflow_split_across_chunks",
        _Case(
            chunks=[b"\xff" * 5, b"\xff" * 4 + b"\x02"],
            expected=_varint.VarintOverflowError(at_index=0),
        ),
    ),
    (
        "propagates_error_partway_through_sequence",
        _Case(
            chunks=[b"\x00\x80\x80\x80"],
            expected=_varint.UnterminatedVarintError(at_index=4),
        ),
    ),
]


class TestIterVarints(unittest.TestCase):
    def test_iter_varints(self) -> None:
        for case_id, case in CASES:
            with self.subTest(case_id):
                if isinstance(case.expected, _varint.VarintError):
                    with self.assertRaises(type(case.expected)) as cm:
                        list(_varint.iter_varints(case.chunks))
                    self.assertEqual(cm.exception.at_index, case.expected.at_index)
                else:
                    self.assertEqual(
                        list(_varint.iter_varints(case.chunks)), case.expected
                    )


if __name__ == "__main__":
    result = unittest.main()
    sys.exit(0 if result.wasSuccessful() else 1)
