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
        if isinstance(rfu, bool) or not isinstance(rfu, int):
            raise TypeError("RFU must be an integer")
        if not 0 <= rfu <= 7:
            raise ValueError("RFU must fit in three bits")
        if isinstance(major, bool) or not isinstance(major, int):
            raise TypeError("Major must be an integer")
        if not isinstance(strict, bool):
            raise TypeError("strict must be a boolean")
        object.__setattr__(self, "mtype", message_type)
        object.__setattr__(self, "rfu", rfu)
        object.__setattr__(self, "major", Major(major))
        object.__setattr__(self, "version", revision)
        if strict and self._frame_type() is not MType.PROPRIETARY and rfu:
            raise ValueError("RFU must be zero in a standard MHDR")

    def _frame_type(self) -> MType:
        """Return a type supported for full-frame dispatch, allowing received RFU."""
        if isinstance(self.mtype, ReservedMType):
            raise ValueError(f"Reserved MType for LoRaWAN {self.version}")
        if self.mtype is not MType.PROPRIETARY and self.major is not Major.R1:
            raise ValueError("Unsupported MHDR Major")
        return self.mtype

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str, strict: bool = True
    ) -> "MHDR":
        """Decode exactly one octet, preserving reserved values when strict is false."""
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("Expected bytes, bytearray, or memoryview")
        view = memoryview(data)
        if view.nbytes != MHDR_SIZE:
            raise ValueError("MHDR must be exactly one octet")
        octet = view.tobytes()[0]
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
