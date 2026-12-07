from peat_mos.pmtiles._errors import Error

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

_MAX_U64_VARINT_LENGTH = 10


class VarintError(Error):
    at_index: int


class UnterminatedVarintError(VarintError):
    def __init__(self, at_index: int) -> None:
        super().__init__(f"unterminated varint at index {at_index}")
        self.at_index = at_index


class VarintOverflowError(VarintError):
    def __init__(self, at_index: int) -> None:
        super().__init__(f"varint at index {at_index} overflows u64")
        self.at_index = at_index


def iter_varints(chunks: "Iterable[bytes]") -> "Iterator[int]":
    value, length, start, position = 0, 0, 0, 0
    for chunk in chunks:
        for byte in chunk:
            if length == 0:
                start = position
            value |= (byte & 0x7F) << (7 * length)
            length += 1
            position += 1
            # The 10th byte carries only bit 63, so anything above 0x01 either
            # exceeds u64 or continues past the maximum varint length.
            if length == _MAX_U64_VARINT_LENGTH and byte > 0x01:
                raise VarintOverflowError(at_index=start)
            if byte < 0x80:
                yield value
                value, length = 0, 0
    if length > 0:
        raise UnterminatedVarintError(at_index=position)
