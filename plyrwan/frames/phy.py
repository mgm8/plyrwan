#
# phy.py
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

"""Structural PHYPayload codec for LoRaWAN 1.0.4 and 1.1."""

from dataclasses import dataclass

from plyrwan.exceptions import (
    FrameLengthError,
    InvalidFieldError,
    InvalidInputTypeError,
)
from plyrwan.frames._wire import _mic_bytes, _unsigned, _wire_bytes
from plyrwan.frames.header import MHDR
from plyrwan.protocol import (
    MHDR_SIZE,
    MIC_SIZE,
    MIN_FHDR_SIZE,
    MType,
    ProtocolVersion,
)

_OPAQUE_TAIL = (MType.JOIN_ACCEPT, MType.PROPRIETARY)


def _message_type(mhdr: int, version: ProtocolVersion, strict: bool = False) -> MType:
    _unsigned(mhdr, 255, "MHDR")
    header = MHDR.from_bytes(bytes([mhdr]), version=version, strict=strict)
    return header._frame_type()


@dataclass(frozen=True, slots=True, init=False)
class PHYPayload:
    """A wire frame with an opaque body and an optional visible, unverified MIC."""

    mhdr: int
    body: bytes
    mic: bytes | None
    version: ProtocolVersion
    mtype: MType

    def __init__(
        self,
        mhdr: int,
        body: bytes | bytearray | memoryview,
        mic: bytes | bytearray | memoryview | None = None,
        *,
        version: str,
    ) -> None:
        """Construct from an MHDR octet, wire body, and separately visible MIC."""
        revision = ProtocolVersion(version)
        mtype = _message_type(mhdr, revision)
        body_bytes = _wire_bytes(body)
        if mtype in _OPAQUE_TAIL:
            if mic is not None:
                if not isinstance(mic, (bytes, bytearray, memoryview)):
                    raise InvalidInputTypeError(
                        "MIC requires bytes, bytearray, or memoryview"
                    )
                raise InvalidFieldError("This frame has no separate MIC")
            mic_bytes = None
        else:
            if mic is None:
                raise FrameLengthError("Expected a four-octet MIC")
            mic_bytes = _mic_bytes(mic)

        # Activation message envelope sizes, TS001-1.0.4 and LoRaWAN 1.1 §6.2.
        if mtype is MType.JOIN_REQUEST:
            if len(body_bytes) != 18:
                raise FrameLengthError("Join Request requires an 18-octet body")
        elif mtype is MType.JOIN_ACCEPT:
            if len(body_bytes) not in (16, 32):
                raise FrameLengthError("Join Accept requires 16 or 32 encrypted octets")
        elif mtype is MType.REJOIN_REQUEST:
            if len(body_bytes) not in (14, 19):
                raise FrameLengthError("Rejoin Request requires a 14- or 19-octet body")
        elif mtype is not MType.PROPRIETARY and len(body_bytes) < MIN_FHDR_SIZE:
            raise FrameLengthError(
                "Data frame is too short for the mandatory FHDR fields"
            )

        object.__setattr__(self, "mhdr", mhdr)
        object.__setattr__(self, "body", body_bytes)
        object.__setattr__(self, "mic", mic_bytes)
        object.__setattr__(self, "version", revision)
        object.__setattr__(self, "mtype", mtype)

    @classmethod
    def from_bytes(
        cls, data: bytes | bytearray | memoryview, *, version: str, strict: bool = False
    ) -> "PHYPayload":
        """Read a complete PHYPayload with the revision supplied by the caller."""
        wire = _wire_bytes(data)
        if not wire:
            raise FrameLengthError("Missing MHDR")
        mhdr = wire[0]
        if _message_type(mhdr, ProtocolVersion(version), strict) in _OPAQUE_TAIL:
            return cls(mhdr, wire[MHDR_SIZE:], version=version)
        if len(wire) < MHDR_SIZE + MIC_SIZE:
            raise FrameLengthError("Frame is too short for a four-octet MIC")
        return cls(mhdr, wire[MHDR_SIZE:-MIC_SIZE], wire[-MIC_SIZE:], version=version)

    def to_bytes(self) -> bytes:
        """Serialize the original MHDR, body, and any visible MIC in wire order."""
        return bytes([self.mhdr]) + self.body + (self.mic or b"")


def _check_header(mhdr: MHDR, expected: MType) -> None:
    if not isinstance(mhdr, MHDR):
        raise InvalidInputTypeError("Expected an MHDR")
    if mhdr._frame_type() is not expected:
        raise InvalidFieldError(f"Expected {expected.name} message type")


def _read_frame(
    data: bytes | bytearray | memoryview, version: str, expected: MType, strict: bool
) -> tuple[MHDR, PHYPayload]:
    phy = PHYPayload.from_bytes(data, version=version, strict=strict)
    if phy.mtype is not expected:
        raise InvalidFieldError(f"Expected {expected.name} message type")
    return MHDR.from_bytes(bytes([phy.mhdr]), version=version, strict=strict), phy
