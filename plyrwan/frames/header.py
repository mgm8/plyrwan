#
# header.py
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

"""LoRaWAN MAC header codec (TS001-1.0.4 and LoRaWAN 1.1, section 4.2)."""

from dataclasses import dataclass

from plyrwan.exceptions import (
    InvalidFieldError,
    InvalidInputTypeError,
    UnsupportedProtocolError,
)
from plyrwan.frames._wire import _unsigned, _wire_bytes
from plyrwan.protocol import (
    MHDR_SIZE,
    Major,
    MType,
    ProtocolVersion,
    ReservedMType,
    resolve_mtype,
)


@dataclass(frozen=True, slots=True, init=False)
class MHDR:
    """Message type, reserved bits and Major carried in one wire octet."""

    mtype: MType | ReservedMType
    rfu: int
    major: Major
    version: ProtocolVersion

    def __init__(
        self,
        mtype: int,
        *,
        version: str,
        rfu: int = 0,
        major: int = Major.R1,
        strict: bool = True,
    ) -> None:
        """Build a header from field values for the selected revision."""
        revision = ProtocolVersion(version)
        message_type = resolve_mtype(mtype, revision)
        _unsigned(rfu, 7, "RFU")
        _unsigned(major, 3, "Major")
        if not isinstance(strict, bool):
            raise InvalidInputTypeError("strict must be a boolean")
        object.__setattr__(self, "mtype", message_type)
        object.__setattr__(self, "rfu", rfu)
        object.__setattr__(self, "major", Major(major))
        object.__setattr__(self, "version", revision)
        if strict and self._frame_type() is not MType.PROPRIETARY and rfu:
            raise InvalidFieldError("RFU must be zero in a standard MHDR")

    def _frame_type(self) -> MType:
        """Return a type supported for full-frame dispatch, allowing received RFU."""
        if isinstance(self.mtype, ReservedMType):
            raise UnsupportedProtocolError(f"Reserved MType for LoRaWAN {self.version}")
        if self.mtype is not MType.PROPRIETARY and self.major is not Major.R1:
            raise UnsupportedProtocolError("Unsupported MHDR Major")
        return self.mtype

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str, strict: bool = True
    ) -> "MHDR":
        """Decode exactly one octet, preserving reserved values when strict is false."""
        wire = _wire_bytes(data, size=MHDR_SIZE, field="MHDR")
        octet = wire[0]
        return cls(
            octet >> 5,
            rfu=(octet >> 2) & 0b111,
            major=octet & 0b11,
            version=version,
            strict=strict,
        )

    def to_bytes(self) -> bytes:
        """Encode all eight header bits in wire order."""
        return bytes([(self.mtype.value << 5) | (self.rfu << 2) | self.major])
