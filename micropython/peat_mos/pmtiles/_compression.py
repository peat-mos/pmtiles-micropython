import io

import deflate

from peat_mos.pmtiles import _spec
from peat_mos.pmtiles._errors import Error

TYPE_CHECKING = False
if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator

_DECOMPRESSED_CHUNK_SIZE = 512


class UnsupportedCompressionError(Error):
    def __init__(self, compression: int) -> None:
        name = _spec.COMPRESSION_NAMES[compression]
        super().__init__(f"unsupported compression: {name}")
        self.compression = compression


class DecompressionFailedError(Error):
    def __init__(self, compression: int, detail: str, cause: BaseException) -> None:
        name = _spec.COMPRESSION_NAMES[compression]
        super().__init__(f"{name} decompression failed: {detail}", cause)
        self.compression = compression
        self.detail = detail


class _ChunkStream(io.IOBase):
    def __init__(self, chunks: "Iterable[bytes]") -> None:
        self._chunks = iter(chunks)
        self._pending = memoryview(b"")

    def readinto(self, buf: bytearray) -> int:
        while not self._pending:
            try:
                self._pending = memoryview(next(self._chunks))
            except StopIteration:
                return 0
        size = min(len(buf), len(self._pending))
        buf[:size] = self._pending[:size]
        self._pending = self._pending[size:]
        return size


# Kept out of decompress() so that decompress() is not itself a generator and
# raises UnsupportedCompressionError when called, not on first iteration.
def _decompress_gzip(chunks: "Iterable[bytes]") -> "Iterator[bytes]":
    stream = deflate.DeflateIO(_ChunkStream(chunks), deflate.GZIP)
    try:
        while True:
            chunk = stream.read(_DECOMPRESSED_CHUNK_SIZE)
            if not chunk:
                return
            yield chunk
    except EOFError as error:
        raise DecompressionFailedError(
            _spec.Compression.GZIP, "truncated gzip stream", error
        )
    except OSError as error:
        raise DecompressionFailedError(
            _spec.Compression.GZIP, "invalid gzip stream", error
        )


def decompress(chunks: "Iterable[bytes]", compression: int) -> "Iterator[bytes]":
    if compression == _spec.Compression.NONE:
        return iter(chunks)
    if compression == _spec.Compression.GZIP:
        return _decompress_gzip(chunks)
    raise UnsupportedCompressionError(compression)
