#
# join.py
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

"""Structural join codecs for TS001-1.0.4 §§6.2.5–6 and LoRaWAN 1.1 §6.2."""

from dataclasses import dataclass
from struct import Struct

from plyrwan.frames._wire import _unsigned, _wire_bytes
from plyrwan.frames.header import MHDR
from plyrwan.frames.phy import PHYPayload
from plyrwan.protocol import MIC_SIZE, MType, ProtocolVersion

_REQUEST = Struct("<QQH")


def _check_header(mhdr: MHDR, expected: MType) -> None:
    if not isinstance(mhdr, MHDR):
        raise TypeError("Expected an MHDR")
    if mhdr._frame_type() is not expected:
        raise ValueError(f"Expected {expected.name} message type")


def _read_join(
    data: bytes | bytearray | memoryview, version: str, expected: MType
) -> tuple[MHDR, PHYPayload]:
    phy = PHYPayload.from_bytes(data, version=version)
    if phy.mtype is not expected:
        raise ValueError(f"Expected {expected.name} message type")
    return MHDR.from_bytes(bytes([phy.mhdr]), version=version, strict=False), phy


@dataclass(frozen=True, slots=True)
class JoinRequest:
    """Complete Join Request with caller-supplied, unverified MIC octets."""

    mhdr: MHDR
    join_eui: int
    dev_eui: int
    dev_nonce: int
    mic: bytes

    def __post_init__(self) -> None:
        """Validate identifiers, nonce, message type and MIC width."""
        _check_header(self.mhdr, MType.JOIN_REQUEST)
        _unsigned(self.join_eui, 2**64 - 1, "JoinEUI")
        _unsigned(self.dev_eui, 2**64 - 1, "DevEUI")
        _unsigned(self.dev_nonce, 0xFFFF, "DevNonce")
        mic = _wire_bytes(self.mic)
        if len(mic) != MIC_SIZE:
            raise ValueError("Expected a four-octet MIC")
        object.__setattr__(self, "mic", mic)

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str
    ) -> "JoinRequest":
        """Read a 23-octet Join Request using the selected revision."""
        mhdr, phy = _read_join(data, version, MType.JOIN_REQUEST)
        join_eui, dev_eui, dev_nonce = _REQUEST.unpack(phy.body)
        assert phy.mic is not None  # PHYPayload validates the Join Request envelope.
        return cls(mhdr, join_eui, dev_eui, dev_nonce, phy.mic)

    def to_bytes(self) -> bytes:
        """Serialize identifiers and nonce least-significant octet first."""
        body = _REQUEST.pack(self.join_eui, self.dev_eui, self.dev_nonce)
        return self.mhdr.to_bytes() + body + self.mic


@dataclass(frozen=True, slots=True)
class JoinAccept:
    """On-air Join Accept with the encrypted MIC inside the ciphertext."""

    mhdr: MHDR
    ciphertext: bytes

    def __post_init__(self) -> None:
        """Validate the encrypted envelope and retain immutable octets."""
        _check_header(self.mhdr, MType.JOIN_ACCEPT)
        phy = PHYPayload(
            self.mhdr.to_bytes()[0], self.ciphertext, version=self.mhdr.version
        )
        object.__setattr__(self, "ciphertext", phy.body)

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str
    ) -> "JoinAccept":
        """Read a complete frame while preserving all encrypted octets."""
        mhdr, phy = _read_join(data, version, MType.JOIN_ACCEPT)
        return cls(mhdr, phy.body)

    def to_bytes(self) -> bytes:
        """Serialize the header followed by the encrypted block."""
        return self.mhdr.to_bytes() + self.ciphertext


@dataclass(frozen=True, slots=True, kw_only=True)
class JoinAcceptPayload:
    """Plain Join Accept fields between MHDR and MIC, supplied by the caller."""

    version: str
    join_nonce: int
    net_id: int
    dev_addr: int
    dl_settings: int
    rx_delay: int
    cf_list: bytes = b""

    def __post_init__(self) -> None:
        """Validate field widths and the optional 16-octet CFList."""
        revision = ProtocolVersion(self.version)
        object.__setattr__(self, "version", revision)
        _unsigned(self.join_nonce, 0xFFFFFF, "JoinNonce")
        _unsigned(self.net_id, 0xFFFFFF, "NetID")
        _unsigned(self.dev_addr, 0xFFFFFFFF, "DevAddr")
        _unsigned(
            self.dl_settings,
            0x7F if revision is ProtocolVersion.V1_0_4 else 0xFF,
            "DLSettings",
        )
        _unsigned(self.rx_delay, 0x0F, "RXDelay")
        cf_list = _wire_bytes(self.cf_list)
        if len(cf_list) not in (0, 16):
            raise ValueError("CFList must be absent or exactly 16 octets")
        object.__setattr__(self, "cf_list", cf_list)

    @property
    def opt_neg(self) -> bool | None:
        """Return the negotiated options bit for 1.1 or None for 1.0.4."""
        if self.version == ProtocolVersion.V1_1:
            return bool(self.dl_settings & 0x80)
        return None

    @property
    def rx1_dr_offset(self) -> int:
        """Return RX1DROffset from DLSettings bits 6 through 4."""
        return (self.dl_settings >> 4) & 7

    @property
    def rx2_data_rate(self) -> int:
        """Return the RX2 data rate index from DLSettings bits 3 through 0."""
        return self.dl_settings & 15

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str
    ) -> "JoinAcceptPayload":
        """Read exactly 12 or 28 plaintext octets, excluding the MIC."""
        wire = _wire_bytes(data)
        if len(wire) not in (12, 28):
            raise ValueError("Expected 12 or 28 plaintext payload octets")
        return cls(
            version=version,
            join_nonce=int.from_bytes(wire[:3], "little"),
            net_id=int.from_bytes(wire[3:6], "little"),
            dev_addr=int.from_bytes(wire[6:10], "little"),
            dl_settings=wire[10],
            rx_delay=wire[11],
            cf_list=wire[12:],
        )

    def to_bytes(self) -> bytes:
        """Serialize the plaintext fields in wire order."""
        return (
            self.join_nonce.to_bytes(3, "little")
            + self.net_id.to_bytes(3, "little")
            + self.dev_addr.to_bytes(4, "little")
            + bytes([self.dl_settings, self.rx_delay])
            + self.cf_list
        )
