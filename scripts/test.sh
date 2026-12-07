#!/bin/sh
set -e
cd "$(dirname "$0")/../micropython"
micropython="${MICROPY_MICROPYTHON:-micropython}"
exec "$micropython" -m unittest discover -s tests "$@"
