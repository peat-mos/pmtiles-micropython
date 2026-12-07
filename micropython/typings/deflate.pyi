from typing import Final, Protocol

AUTO: Final[int]
RAW: Final[int]
ZLIB: Final[int]
GZIP: Final[int]

# DeflateIO accepts any stream-like object, not only io.IOBase subclasses:
# decompressing reads from it with readinto(), compressing writes to it with write().
class _ReadableStream(Protocol):
    def readinto(self, buf: bytearray, /) -> int: ...

class _WritableStream(Protocol):
    def write(self, buf: bytes, /) -> int: ...

class DeflateIO:
    def __init__(
        self,
        stream: _ReadableStream | _WritableStream,
        format: int = ...,
        wbits: int = ...,
        close: bool = ...,
        /,
    ) -> None: ...
    def read(self, size: int = ..., /) -> bytes: ...
    def readinto(self, buf: bytearray | memoryview, size: int = ..., /) -> int: ...
    def readline(self, size: int = ..., /) -> bytes: ...
    def write(self, buf: bytes | bytearray | memoryview, /) -> int: ...
    def close(self) -> None: ...
