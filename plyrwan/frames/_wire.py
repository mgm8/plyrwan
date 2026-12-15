#
# _wire.py
#
# Copyright The PLyRWAN Contributors.
#
# This file is part of PLyRWAN library.
#
# PLyRWAN library is free software: you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# PLyRWAN library is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with PLyRWAN library. If not, see <http://www.gnu.org/licenses/>.
#

"""Shared input validation for wire codecs."""

from plyrwan.exceptions import (
    FrameLengthError,
    InvalidFieldError,
    InvalidInputTypeError,
)
from plyrwan.protocol import MIC_SIZE


def _wire_bytes(
    value: bytes | bytearray | memoryview,
    *,
    size: int | None = None,
    field: str = "Wire data",
) -> bytes:
    if not isinstance(value, (bytes, bytearray, memoryview)):
        raise InvalidInputTypeError(f"{field} requires bytes, bytearray, or memoryview")
    try:
        length = value.nbytes if isinstance(value, memoryview) else len(value)
    except ValueError:
        raise InvalidInputTypeError(f"{field} requires a readable buffer") from None
    if size is not None and length != size:
        raise FrameLengthError(f"{field} must be exactly {size} octets")
    return bytes(value)


def _unsigned(value: int, maximum: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidInputTypeError(f"{name} must be an integer")
    if not 0 <= value <= maximum:
        raise InvalidFieldError(f"{name} must be between 0 and {maximum}")


def _mic_bytes(value: bytes | bytearray | memoryview) -> bytes:
    return _wire_bytes(value, size=MIC_SIZE, field="MIC")
