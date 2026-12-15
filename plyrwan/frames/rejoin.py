#
# rejoin.py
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

"""LoRaWAN 1.1 Rejoin Request codecs (sections 6.2.4.1 and 6.2.4.2)."""

from dataclasses import dataclass
from struct import Struct

from plyrwan.exceptions import (
    FrameLengthError,
    InvalidFieldError,
    UnsupportedProtocolError,
)
from plyrwan.frames._wire import _mic_bytes, _unsigned
from plyrwan.frames.header import MHDR
from plyrwan.frames.phy import _check_header, _read_frame
from plyrwan.protocol import MType

# DevEUI and RJcount follow the subtype-specific identifier in all three layouts.
_DEVICE_COUNTER = Struct("<QH")


def _identifier_size(rejoin_type: int) -> int:
    _unsigned(rejoin_type, 255, "RejoinType")
    if rejoin_type in (0, 2):
        return 3
    if rejoin_type == 1:
        return 8
    raise UnsupportedProtocolError(f"Unsupported RejoinType: {rejoin_type}")


@dataclass(frozen=True, slots=True, kw_only=True)
class RejoinRequest:
    """Complete Rejoin Request with a transmitted counter and unverified MIC."""

    mhdr: MHDR
    rejoin_type: int
    dev_eui: int
    rj_count: int
    mic: bytes
    net_id: int | None = None
    join_eui: int | None = None

    def __post_init__(self) -> None:
        """Validate the subtype-specific identifier and common fields."""
        _check_header(self.mhdr, MType.REJOIN_REQUEST)
        _identifier_size(self.rejoin_type)
        if self.rejoin_type == 1:
            if self.join_eui is None or self.net_id is not None:
                raise InvalidFieldError(
                    "Rejoin type 1 requires only JoinEUI as its identifier"
                )
            _unsigned(self.join_eui, 2**64 - 1, "JoinEUI")
        else:
            if self.net_id is None or self.join_eui is not None:
                raise InvalidFieldError(
                    "Rejoin types 0 and 2 require only NetID as their identifier"
                )
            _unsigned(self.net_id, 0xFFFFFF, "NetID")
        _unsigned(self.dev_eui, 2**64 - 1, "DevEUI")
        _unsigned(self.rj_count, 0xFFFF, "RJcount")
        object.__setattr__(self, "mic", _mic_bytes(self.mic))

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str, strict: bool = False
    ) -> "RejoinRequest":
        """Decode a complete LoRaWAN 1.1 Rejoin Request using its subtype."""
        mhdr, phy = _read_frame(data, version, MType.REJOIN_REQUEST, strict)
        subtype = phy.body[0]
        end = 1 + _identifier_size(subtype)
        if len(phy.body) != end + _DEVICE_COUNTER.size:
            raise FrameLengthError(f"Invalid body length for Rejoin type {subtype}")
        identifier = int.from_bytes(phy.body[1:end], "little")
        dev_eui, count = _DEVICE_COUNTER.unpack_from(phy.body, end)
        assert phy.mic is not None  # PHYPayload validates the Rejoin Request envelope.
        return cls(
            mhdr=mhdr,
            rejoin_type=subtype,
            dev_eui=dev_eui,
            rj_count=count,
            mic=phy.mic,
            net_id=identifier if subtype != 1 else None,
            join_eui=identifier if subtype == 1 else None,
        )

    def to_bytes(self) -> bytes:
        """Serialize identifiers and the counter in little-endian order."""
        if self.join_eui is not None:
            identifier = self.join_eui.to_bytes(8, "little")
        else:
            assert self.net_id is not None
            identifier = self.net_id.to_bytes(3, "little")
        return (
            self.mhdr.to_bytes()
            + bytes([self.rejoin_type])
            + identifier
            + _DEVICE_COUNTER.pack(self.dev_eui, self.rj_count)
            + self.mic
        )
