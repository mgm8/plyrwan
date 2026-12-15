#
# proprietary.py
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

"""Proprietary frames for LoRaWAN 1.0.4 and 1.1 (section 4.2.1)."""

from dataclasses import dataclass

from plyrwan.frames._wire import _wire_bytes
from plyrwan.frames.header import MHDR
from plyrwan.frames.phy import _check_header, _read_frame
from plyrwan.protocol import MType


@dataclass(frozen=True, slots=True)
class ProprietaryFrame:
    """Original proprietary header and all following vendor-defined octets."""

    mhdr: MHDR
    body: bytes

    def __post_init__(self) -> None:
        """Require a proprietary MType and retain an immutable body."""
        _check_header(self.mhdr, MType.PROPRIETARY)
        object.__setattr__(self, "body", _wire_bytes(self.body))

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str, strict: bool = False
    ) -> "ProprietaryFrame":
        """Read a proprietary frame, including any vendor-defined trailer."""
        mhdr, phy = _read_frame(data, version, MType.PROPRIETARY, strict)
        return cls(mhdr, phy.body)

    def to_bytes(self) -> bytes:
        """Serialize all original header and body octets."""
        return self.mhdr.to_bytes() + self.body
