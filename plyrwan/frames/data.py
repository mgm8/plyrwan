#
# data.py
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

"""LoRaWAN 1.0.4 and 1.1 data frame and MACPayload codecs."""

from dataclasses import dataclass, field

from plyrwan.exceptions import (
    FrameLengthError,
    InvalidFieldError,
    InvalidInputTypeError,
)
from plyrwan.frames._wire import _mic_bytes, _unsigned, _wire_bytes
from plyrwan.frames.header import MHDR
from plyrwan.frames.phy import PHYPayload
from plyrwan.protocol import (
    DEV_ADDR_SIZE,
    FCNT_SIZE,
    FCTRL_SIZE,
    MAX_FOPTS_SIZE,
    MIN_FHDR_SIZE,
    Direction,
    MType,
    ProtocolVersion,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class FHDR:
    """Data-frame address, direction-specific control flags and on-wire counter."""

    dev_addr: int
    fcnt: int
    direction: Direction
    version: str
    fopts: bytes = b""
    adr: bool = False
    ack: bool = False
    adr_ack_req: bool = False
    class_b: bool = False
    f_pending: bool = False
    _rfu: bool = field(default=False, init=False, repr=False)

    def __post_init__(self) -> None:
        """Validate field widths and the flags applicable to the selected direction."""
        _unsigned(self.dev_addr, 0xFFFFFFFF, "DevAddr")
        _unsigned(self.fcnt, 0xFFFF, "FCnt")
        _unsigned(self.direction, 1, "Direction")
        object.__setattr__(self, "direction", Direction(self.direction))
        object.__setattr__(self, "version", ProtocolVersion(self.version))
        object.__setattr__(self, "fopts", _wire_bytes(self.fopts))
        if len(self.fopts) > MAX_FOPTS_SIZE:
            raise FrameLengthError("FOpts exceeds 15 octets")
        flags = (self.adr, self.ack, self.adr_ack_req, self.class_b, self.f_pending)
        if not all(isinstance(flag, bool) for flag in flags):
            raise InvalidInputTypeError("FCtrl flags must be booleans")
        if self.direction is Direction.UPLINK and self.f_pending:
            raise InvalidFieldError("FPending is a downlink flag")
        if self.direction is Direction.DOWNLINK and (self.adr_ack_req or self.class_b):
            raise InvalidFieldError("ADRACKReq and ClassB are uplink flags")

    @property
    def fopts_len(self) -> int:
        """Return the number of FOpts octets encoded in FCtrl."""
        return len(self.fopts)

    @property
    def fctrl(self) -> int:
        """Pack control flags and the derived FOptsLen into one octet."""
        bit6 = self.adr_ack_req or self._rfu
        bit4 = self.class_b or self.f_pending
        return self.adr << 7 | bit6 << 6 | self.ack << 5 | bit4 << 4 | self.fopts_len

    @classmethod
    def _read_prefix(
        cls, wire: bytes, direction: Direction, version: str, strict: bool
    ) -> tuple["FHDR", int]:
        if len(wire) < MIN_FHDR_SIZE:
            raise FrameLengthError("Truncated fixed FHDR fields")
        fctrl = wire[DEV_ADDR_SIZE]
        end = MIN_FHDR_SIZE + (fctrl & 0x0F)
        if end > len(wire):
            raise FrameLengthError("Truncated FOpts")
        uplink = direction == Direction.UPLINK
        if not isinstance(strict, bool):
            raise InvalidInputTypeError("strict must be a boolean")
        if strict and not uplink and fctrl & 0x40:
            raise InvalidFieldError("RFU must be zero in downlink FCtrl")
        header = cls(
            dev_addr=int.from_bytes(wire[:DEV_ADDR_SIZE], "little"),
            fcnt=int.from_bytes(
                wire[DEV_ADDR_SIZE + FCTRL_SIZE : MIN_FHDR_SIZE], "little"
            ),
            direction=direction,
            version=version,
            fopts=wire[MIN_FHDR_SIZE:end],
            adr=bool(fctrl & 0x80),
            adr_ack_req=uplink and bool(fctrl & 0x40),
            ack=bool(fctrl & 0x20),
            class_b=uplink and bool(fctrl & 0x10),
            f_pending=not uplink and bool(fctrl & 0x10),
        )
        # Preserve the received downlink RFU bit for capture reserialization.
        object.__setattr__(header, "_rfu", not uplink and bool(fctrl & 0x40))
        return header, end

    @classmethod
    def from_bytes(
        cls,
        data: bytes | bytearray | memoryview,
        *,
        direction: Direction,
        version: str,
        strict: bool = False,
    ) -> "FHDR":
        """Read exactly one FHDR, including the FOpts declared by FCtrl."""
        wire = _wire_bytes(data)
        header, end = cls._read_prefix(wire, direction, version, strict)
        if end != len(wire):
            raise FrameLengthError("Unexpected octets after FHDR")
        return header

    def to_bytes(self) -> bytes:
        """Serialize the address and low 16 counter bits in little-endian order."""
        return (
            self.dev_addr.to_bytes(DEV_ADDR_SIZE, "little")
            + bytes([self.fctrl])
            + self.fcnt.to_bytes(FCNT_SIZE, "little")
            + self.fopts
        )


@dataclass(frozen=True, slots=True)
class MACPayload:
    """FHDR and optional port followed by opaque FRMPayload octets."""

    fhdr: FHDR
    fport: int | None = None
    frm_payload: bytes = b""

    def __post_init__(self) -> None:
        """Validate port presence and MAC command transport (section 4.3.1.6)."""
        if not isinstance(self.fhdr, FHDR):
            raise InvalidInputTypeError("Expected an FHDR")
        object.__setattr__(self, "frm_payload", _wire_bytes(self.frm_payload))
        if self.fport is None:
            if self.frm_payload:
                raise InvalidFieldError("FRMPayload requires FPort")
        else:
            _unsigned(self.fport, 255, "FPort")
            if self.fport == 0 and self.fhdr.fopts:
                raise InvalidFieldError("FPort zero cannot accompany FOpts")

    @classmethod
    def from_bytes(
        cls,
        data: bytes | bytearray | memoryview,
        *,
        direction: Direction,
        version: str,
        strict: bool = False,
    ) -> "MACPayload":
        """Read a data MACPayload starting at DevAddr and ending before the MIC."""
        wire = _wire_bytes(data)
        header, end = FHDR._read_prefix(wire, direction, version, strict)
        if end == len(wire):
            return cls(header)
        return cls(header, wire[end], wire[end + 1 :])

    def to_bytes(self) -> bytes:
        """Serialize the header and any port and payload octets."""
        port = b"" if self.fport is None else bytes([self.fport])
        return self.fhdr.to_bytes() + port + self.frm_payload


def _data_direction(mtype: MType) -> Direction:
    if mtype in (MType.UNCONFIRMED_DATA_UP, MType.CONFIRMED_DATA_UP):
        return Direction.UPLINK
    if mtype in (MType.UNCONFIRMED_DATA_DOWN, MType.CONFIRMED_DATA_DOWN):
        return Direction.DOWNLINK
    raise InvalidFieldError("Expected a data message type")


@dataclass(frozen=True, slots=True)
class DataFrame:
    """Complete data frame with an opaque MIC (LoRaWAN 1.0.4 and 1.1, §4)."""

    mhdr: MHDR
    mac_payload: MACPayload
    mic: bytes

    def __post_init__(self) -> None:
        """Check that the header and payload describe the same frame."""
        if not isinstance(self.mhdr, MHDR) or not isinstance(
            self.mac_payload, MACPayload
        ):
            raise InvalidInputTypeError("Expected an MHDR and a MACPayload")
        fhdr = self.mac_payload.fhdr
        if self.direction is not fhdr.direction:
            raise InvalidFieldError("FHDR direction conflicts with MHDR message type")
        if self.mhdr.version != fhdr.version:
            raise InvalidFieldError("MHDR and FHDR protocol revisions differ")
        object.__setattr__(self, "mic", _mic_bytes(self.mic))

    @property
    def direction(self) -> Direction:
        """Return the direction specified by the MHDR message type."""
        return _data_direction(self.mhdr._frame_type())

    @property
    def confirmed(self) -> bool:
        """Return whether this frame requests acknowledgment (section 4.2.1)."""
        return self.mhdr.mtype in (MType.CONFIRMED_DATA_UP, MType.CONFIRMED_DATA_DOWN)

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str, strict: bool = False
    ) -> "DataFrame":
        """Read a wire frame using its message type to interpret the MACPayload."""
        phy = PHYPayload.from_bytes(data, version=version, strict=strict)
        direction = _data_direction(phy.mtype)
        mhdr = MHDR.from_bytes(bytes([phy.mhdr]), version=phy.version, strict=strict)
        payload = MACPayload.from_bytes(
            phy.body, direction=direction, version=phy.version, strict=strict
        )
        assert phy.mic is not None  # PHYPayload requires a visible MIC for data frames.
        return cls(mhdr, payload, phy.mic)

    def to_bytes(self) -> bytes:
        """Serialize MHDR, MACPayload and the supplied MIC in wire order."""
        return self.mhdr.to_bytes() + self.mac_payload.to_bytes() + self.mic
