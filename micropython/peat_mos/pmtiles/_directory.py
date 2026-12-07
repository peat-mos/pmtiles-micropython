from array import array

from peat_mos.pmtiles import _spec, _varint
from peat_mos.pmtiles._errors import Error

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable


class DirectoryError(Error): ...


class MalformedDirectoryError(DirectoryError):
    def __init__(self, cause: BaseException) -> None:
        super().__init__("malformed directory", cause)


class EmptyDirectoryError(DirectoryError):
    def __init__(self) -> None:
        super().__init__("directory has no entries")


class ZeroLengthDirectoryEntryError(DirectoryError):
    def __init__(self) -> None:
        super().__init__("directory entry has zero length")


class ContiguousOffsetOnFirstDirectoryEntryError(DirectoryError):
    def __init__(self) -> None:
        super().__init__("first directory entry has a contiguous offset")


def search_directory(
    chunks: "Iterable[bytes]", tile_id: int
) -> "_spec.DirectoryEntry | None":
    varints = _varint.iter_varints(chunks)
    try:
        entry_count = next(varints)
        if entry_count == 0:
            raise EmptyDirectoryError()

        match_index, match_tile_id, tile_id_so_far = -1, 0, 0
        for i in range(entry_count):
            tile_id_so_far += next(varints)
            if tile_id_so_far <= tile_id:
                match_index, match_tile_id = i, tile_id_so_far
        if match_index < 0:
            return None

        match_run_length = 0
        for i in range(entry_count):
            run_length = next(varints)
            if i == match_index:
                match_run_length = run_length
        is_leaf_pointer = match_run_length == 0
        is_past_run = tile_id >= match_tile_id + match_run_length
        if not is_leaf_pointer and is_past_run:
            return None

        lengths = array("Q")
        has_zero_length = False
        for _ in range(entry_count):
            length = next(varints)
            if length == 0:
                has_zero_length = True
            lengths.append(length)
        if has_zero_length:
            raise ZeroLengthDirectoryEntryError()

        last_explicit_index, last_explicit_offset = 0, 0
        for i in range(match_index + 1):
            encoded_offset = next(varints)
            if encoded_offset > 0:
                last_explicit_index, last_explicit_offset = i, encoded_offset - 1
            elif i == 0:
                raise ContiguousOffsetOnFirstDirectoryEntryError()
    except (_varint.VarintError, StopIteration) as error:
        raise MalformedDirectoryError(error)

    return _spec.DirectoryEntry(
        tile_id=match_tile_id,
        offset=last_explicit_offset + sum(lengths[last_explicit_index:match_index]),
        length=lengths[match_index],
        run_length=match_run_length,
    )
