#!/bin/sh
set -e
cd "$(dirname "$0")/../micropython"
# Keep the version in step with the micropython-stdlib-stubs pin in micropython/pyproject.toml.
uv pip install --target tests/typings --no-deps "micropython-unix-stubs==1.28.*"
