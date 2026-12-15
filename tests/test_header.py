#
# test_header.py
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
#

"""Check MHDR wire values and their integration with PHYPayload."""

import pytest

from plyrwan.frames import MHDR, PHYPayload
from plyrwan.protocol import Major, MType, ProtocolVersion, ReservedMType


@pytest.mark.parametrize("version", list(ProtocolVersion))
@pytest.mark.parametrize(
    ("wire", "mtype"),
    [
        (b"\x00", MType.JOIN_REQUEST),
        (b"\x20", MType.JOIN_ACCEPT),
        (b"\x40", MType.UNCONFIRMED_DATA_UP),
        (b"\x60", MType.UNCONFIRMED_DATA_DOWN),
        (b"\x80", MType.CONFIRMED_DATA_UP),
        (b"\xa0", MType.CONFIRMED_DATA_DOWN),
        (b"\xc0", MType.REJOIN_REQUEST),
        (b"\xe0", MType.PROPRIETARY),
    ],
)
def test_message_type_vectors(
    wire: bytes, mtype: MType, version: ProtocolVersion
) -> None:
    """Use TS001-1.0.4 table 4 and LoRaWAN 1.1 table 1 for both directions."""
    if mtype is MType.REJOIN_REQUEST and version is ProtocolVersion.V1_0_4:
        assert (
            MHDR.from_bytes(wire, version=version, strict=False).mtype
            is ReservedMType.RFU
        )
        with pytest.raises(ValueError, match="Reserved MType"):
            MHDR.from_bytes(wire, version=version)
        with pytest.raises(ValueError, match="Reserved MType"):
            MHDR(mtype, version=version)
        return
    header = MHDR.from_bytes(wire, version=version)
    assert header.version is version
    assert header.mtype is mtype
    assert header.rfu == 0
    assert header.major is Major.R1
    assert MHDR(mtype, version=version).to_bytes() == wire


@pytest.mark.parametrize(
    ("wire", "rfu", "major"),
    [(b"\x54", 5, Major.R1), (b"\x41", 0, Major.RFU_1), (b"\x5e", 7, Major.RFU_2)],
)
def test_reserved_fields(wire: bytes, rfu: int, major: Major) -> None:
    """Strict validation and capture inspection use the same bit positions."""
    with pytest.raises(ValueError):
        MHDR.from_bytes(wire, version="1.1")
    with pytest.raises(ValueError):
        MHDR(MType.UNCONFIRMED_DATA_UP, rfu=rfu, major=major, version="1.1")
    header = MHDR.from_bytes(wire, version="1.1", strict=False)
    assert header.mtype is MType.UNCONFIRMED_DATA_UP
    assert header.rfu == rfu and header.major is major
    assert MHDR(2, rfu=rfu, major=major, version="1.1", strict=False).to_bytes() == wire


@pytest.mark.parametrize("version", list(ProtocolVersion))
def test_inspect_every_octet(version: ProtocolVersion) -> None:
    """Every bit pattern survives inspection even for reserved headers."""
    for octet in range(256):
        wire = bytes([octet])
        assert MHDR.from_bytes(wire, version=version, strict=False).to_bytes() == wire


def test_frame_inspection() -> None:
    """Retain received RFU and proprietary bits through both PHYPayload entry points."""
    for octet, tail in [(0x54, bytes(11)), (0xFF, b"vendor")]:
        wire = bytes([octet]) + tail
        frame = PHYPayload.from_bytes(wire, version="1.0.4")
        assert frame.mhdr == octet
        assert frame.to_bytes() == wire
        assert (
            PHYPayload(octet, frame.body, frame.mic, version="1.0.4").to_bytes() == wire
        )


def test_invalid_inputs() -> None:
    """Reject malformed buffers and fields even during permissive inspection."""
    for wire in (b"", b"\x00\x00"):
        with pytest.raises(ValueError):
            MHDR.from_bytes(wire, version="1.1", strict=False)
    with pytest.raises(TypeError):
        MHDR.from_bytes(0x40, version="1.1")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        MHDR.from_bytes(b"\x40", version="1.0.3", strict=False)
    for mtype, rfu, major in [
        (-1, 0, 0),
        (8, 0, 0),
        (0, -1, 0),
        (0, 8, 0),
        (0, 0, -1),
        (0, 0, 4),
    ]:
        with pytest.raises(ValueError):
            MHDR(mtype, rfu=rfu, major=major, version="1.1", strict=False)
    for mtype, rfu, major in [(False, 0, 0), (0, True, 0), (0, 0, False)]:
        with pytest.raises(TypeError):
            MHDR(mtype, rfu=rfu, major=major, version="1.1")
    with pytest.raises(TypeError):
        MHDR(2, version="1.1", strict=1)  # type: ignore[arg-type]


def test_mutable_input() -> None:
    """Accept an octet from a mutable buffer without retaining the backing storage."""
    raw = bytearray(b"\x40")
    headers = [MHDR.from_bytes(buf, version="1.1") for buf in (raw, memoryview(raw))]
    raw[0] = 0
    assert all(header.to_bytes() == b"\x40" for header in headers)
