#
# test_data.py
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

"""Wire vectors for the LoRaWAN 1.0.4 and 1.1 data MACPayload codecs."""

import pytest

from plyrwan.frames import FHDR, MACPayload, PHYPayload
from plyrwan.protocol import Direction, ProtocolVersion

UP = Direction.UPLINK
DOWN = Direction.DOWNLINK


@pytest.mark.parametrize("version", list(ProtocolVersion))
def test_published_uplink(version: ProtocolVersion) -> None:
    """Decode the lora-packet README vector and independently build its body."""
    wire = bytes.fromhex("40f17dbe4900020001954378762b11ff0d")
    frame = PHYPayload.from_bytes(wire, version=version)
    payload = MACPayload.from_bytes(frame.body, direction=UP, version=frame.version)
    header = FHDR(dev_addr=0x49BE7DF1, fcnt=2, direction=UP, version=version)
    assert payload.fhdr == header
    assert header.fctrl == 0
    assert payload.fport == 1
    assert payload.frm_payload == bytes.fromhex("95437876")
    assert MACPayload(header, 1, bytes.fromhex("95437876")).to_bytes() == bytes.fromhex(
        "f17dbe490002000195437876"
    )


@pytest.mark.parametrize("version", list(ProtocolVersion))
def test_downlink_vector(version: ProtocolVersion) -> None:
    """Use a hand-encoded §4.3.1 downlink with ADR, ACK, FPending and two FOpts."""
    header_wire = bytes.fromhex("01234567 b2 cdab dead")
    body_wire = bytes.fromhex("01234567 b2 cdab dead 03 0088ff")
    header = FHDR(
        dev_addr=0x67452301,
        fcnt=0xABCD,
        direction=DOWN,
        version=version,
        adr=True,
        ack=True,
        f_pending=True,
        fopts=b"\xde\xad",
    )
    payload = MACPayload(header, 3, bytes.fromhex("0088ff"))
    assert header.fctrl == 0xB2
    assert header.to_bytes() == header_wire
    assert payload.to_bytes() == body_wire
    assert FHDR.from_bytes(header_wire, direction=DOWN, version=version) == header
    assert MACPayload.from_bytes(body_wire, direction=DOWN, version=version) == payload


def test_direction_flags_and_reserved_bit() -> None:
    """The same received control octet has different uplink and downlink meanings."""
    wire = bytes.fromhex("00000000 50 0000")
    up = FHDR.from_bytes(wire, direction=UP, version="1.1")
    down = FHDR.from_bytes(wire, direction=DOWN, version="1.1")
    assert up.class_b and up.adr_ack_req and not up.f_pending
    assert down.f_pending and not down.class_b and not down.adr_ack_req
    assert up.to_bytes() == down.to_bytes() == wire
    assert (
        FHDR(dev_addr=0, fcnt=0, direction=DOWN, version="1.1", f_pending=True).fctrl
        == 0x10
    )


def test_maximum_options_and_no_port() -> None:
    """The final option at the 15-octet limit belongs to FHDR."""
    wire = bytearray.fromhex("ffffffff 0f ffff 000102030405060708090a0b0c0d0e")
    payload = MACPayload.from_bytes(memoryview(wire), direction=UP, version="1.1")
    assert payload.fhdr.fopts_len == 15
    assert payload.fhdr.fopts == bytes(range(15))
    assert payload.fport is None and payload.frm_payload == b""
    assert payload.to_bytes() == wire
    wire[-1] = 0xFF
    assert payload.fhdr.fopts[-1] == 14


@pytest.mark.parametrize(
    ("tail", "port", "body"),
    [
        (b"", None, b""),
        (b"\x00\xab", 0, b"\xab"),
        (b"\x01", 1, b""),
    ],
)
def test_optional_port(tail: bytes, port: int | None, body: bytes) -> None:
    """Track presence separately from the port value and the payload length."""
    wire = bytes(7) + tail
    payload = MACPayload.from_bytes(wire, direction=DOWN, version="1.0.4")
    assert (payload.fport, payload.frm_payload) == (port, body)
    assert payload.to_bytes() == wire


@pytest.mark.parametrize("length", range(9))
def test_truncated_header(length: int) -> None:
    """Reject truncation in each field, including the final declared option."""
    wire = bytes.fromhex("12345678 02 0102 0304")[:length]
    for codec in (FHDR, MACPayload):
        with pytest.raises(ValueError, match="Truncated"):
            codec.from_bytes(wire, direction=UP, version="1.1")


def test_invalid_layouts() -> None:
    """Reject contradictory components and distinguish a header from a full body."""
    header = FHDR(dev_addr=1, fcnt=0, direction=UP, version="1.1", fopts=b"x")
    with pytest.raises(ValueError, match="after FHDR"):
        FHDR.from_bytes(header.to_bytes() + b"x", direction=UP, version="1.1")
    with pytest.raises(ValueError, match="FPort"):
        MACPayload(header, None, b"x")
    with pytest.raises(ValueError, match="FOpts"):
        MACPayload(header, 0, b"x")
    with pytest.raises(ValueError, match="FOpts"):
        MACPayload.from_bytes(header.to_bytes() + b"\x00x", direction=UP, version="1.1")
    for port in (-1, 256):
        with pytest.raises(ValueError):
            MACPayload(header, port)
    with pytest.raises(TypeError):
        MACPayload(header, True)
    with pytest.raises(TypeError):
        MACPayload(None)  # type: ignore[arg-type]


def test_invalid_header_components() -> None:
    """Check widths, revision, direction and flags before serialization."""
    for addr, count in [(-1, 0), (1 << 32, 0), (0, -1), (0, 1 << 16)]:
        with pytest.raises(ValueError):
            FHDR(dev_addr=addr, fcnt=count, direction=UP, version="1.1")
    with pytest.raises(ValueError):
        FHDR(dev_addr=0, fcnt=0, direction=UP, version="1.0.3")
    with pytest.raises(ValueError):
        FHDR(dev_addr=0, fcnt=0, direction=UP, version="1.1", fopts=bytes(16))
    with pytest.raises(TypeError):
        FHDR(dev_addr=0, fcnt=0, direction=UP, version="1.1", adr=2)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        FHDR(dev_addr=0, fcnt=0, direction=UP, version="1.1", f_pending=True)
    with pytest.raises(ValueError):
        FHDR(dev_addr=0, fcnt=0, direction=DOWN, version="1.1", class_b=True)
