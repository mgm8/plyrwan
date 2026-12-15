#
# test_data_frame.py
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

"""Full-frame wire vectors for LoRaWAN 1.0.4 and 1.1."""

import pytest

from plyrwan.exceptions import FrameLengthError
from plyrwan.frames import FHDR, MHDR, DataFrame, MACPayload
from plyrwan.protocol import Direction, MType, ProtocolVersion


@pytest.mark.parametrize("version", list(ProtocolVersion))
@pytest.mark.parametrize(
    ("mtype", "direction", "confirmed", "ack", "wire_hex"),
    [
        # Published lora-packet README vector used by the PHYPayload codec.
        (
            MType.UNCONFIRMED_DATA_UP,
            Direction.UPLINK,
            False,
            False,
            "40 f17dbe49 00 0200 01 95437876 2b11ff0d",
        ),
        # Hand-encoded vectors using §4.2.1 and §4.3; MIC values are opaque.
        (
            MType.UNCONFIRMED_DATA_DOWN,
            Direction.DOWNLINK,
            False,
            True,
            "60 78563412 32 3412 aabb 02 fe00 01020304",
        ),
        (
            MType.CONFIRMED_DATA_UP,
            Direction.UPLINK,
            True,
            False,
            "80 78563412 10 3412 01020304",
        ),
        (
            MType.CONFIRMED_DATA_DOWN,
            Direction.DOWNLINK,
            True,
            False,
            "a0 78563412 10 3412 00 99 01020304",
        ),
    ],
)
def test_complete_frame_vectors(
    version: ProtocolVersion,
    mtype: MType,
    direction: Direction,
    confirmed: bool,
    ack: bool,
    wire_hex: str,
) -> None:
    """Check independent component and wire expectations in both directions."""
    if mtype is MType.UNCONFIRMED_DATA_UP:
        header = FHDR(dev_addr=0x49BE7DF1, fcnt=2, direction=direction, version=version)
        payload = MACPayload(header, 1, bytes.fromhex("95437876"))
        mic = bytes.fromhex("2b11ff0d")
    else:
        header = FHDR(
            dev_addr=0x12345678,
            fcnt=0x1234,
            direction=direction,
            version=version,
            ack=ack,
            class_b=direction is Direction.UPLINK,
            f_pending=direction is Direction.DOWNLINK,
            fopts=b"\xaa\xbb" if ack else b"",
        )
        if mtype is MType.UNCONFIRMED_DATA_DOWN:
            payload = MACPayload(header, 2, b"\xfe\x00")
        elif mtype is MType.CONFIRMED_DATA_DOWN:
            payload = MACPayload(header, 0, b"\x99")
        else:
            payload = MACPayload(header)
        mic = bytes.fromhex("01020304")
    wire = bytes.fromhex(wire_hex)
    expected = DataFrame(MHDR(mtype, version=version), payload, mic)
    assert expected.to_bytes() == wire
    decoded = DataFrame.from_bytes(wire, version=version)
    assert decoded == expected
    assert decoded.direction is direction
    assert decoded.confirmed is confirmed
    assert decoded.mac_payload.fhdr.ack is ack
    assert decoded.to_bytes() == wire


def test_capture_preserves_rfu_and_ciphertext() -> None:
    """Retain MHDR and downlink FCtrl reserved bits and snapshot mutable input."""
    wire = bytes.fromhex("ac 78563412 52 3412 8aee 01 007f 01020304")
    buffer = bytearray(wire)
    frame = DataFrame.from_bytes(memoryview(buffer), version="1.1")
    buffer[:] = bytes(len(buffer))
    assert frame.mhdr.rfu == 3
    assert frame.mac_payload.fhdr.fctrl == 0x52
    assert frame.mac_payload.fhdr.fopts == b"\x8a\xee"
    assert frame.mac_payload.frm_payload == b"\x00\x7f"
    assert frame.to_bytes() == wire


@pytest.mark.parametrize(
    "wire", [b"\x00" + bytes(22), b"\x20" + bytes(16), b"\xc0" + bytes(18), b"\xe0abc"]
)
def test_non_data_types(wire: bytes) -> None:
    """Reject valid envelopes for other message types."""
    with pytest.raises(ValueError, match="data message type"):
        DataFrame.from_bytes(wire, version="1.1")


@pytest.mark.parametrize(
    "wire",
    [
        b"",
        b"\x40\x01",
        b"\xa0" + bytes(10),
        bytes.fromhex("80 00000000 02 0000 aa 00000000"),
    ],
)
def test_truncated_frame(wire: bytes) -> None:
    """Check truncation in the envelope and in the nested FOpts field."""
    with pytest.raises(ValueError):
        DataFrame.from_bytes(wire, version="1.1")


def test_inconsistent_components() -> None:
    """Enforce direction, revision, supported Major and MIC width on construction."""
    header = MHDR(MType.CONFIRMED_DATA_UP, version="1.1")
    payload = MACPayload(
        FHDR(dev_addr=0, fcnt=0, direction=Direction.UPLINK, version="1.1")
    )
    with pytest.raises(ValueError, match="direction"):
        DataFrame(MHDR(MType.CONFIRMED_DATA_DOWN, version="1.1"), payload, bytes(4))
    with pytest.raises(ValueError, match="revisions"):
        DataFrame(MHDR(MType.CONFIRMED_DATA_UP, version="1.0.4"), payload, bytes(4))
    with pytest.raises(ValueError, match="Major"):
        DataFrame(MHDR(4, major=1, version="1.1", strict=False), payload, bytes(4))
    for length in (0, 3, 5):
        with pytest.raises(ValueError, match="MIC"):
            DataFrame(header, payload, bytes(length))
    with pytest.raises(TypeError):
        DataFrame(header, b"", bytes(4))  # type: ignore[arg-type]


@pytest.mark.parametrize("version", list(ProtocolVersion))
def test_maximum_options_at_mic_boundary(version: ProtocolVersion) -> None:
    """Decode 15 FOpts octets ending at the MIC, per section 4.3.1."""
    # Synthetic layout: MHDR | DevAddr | FCtrl | FCnt | FOpts | MIC.
    wire = bytes.fromhex("40 04030201 0f ffff 000102030405060708090a0b0c0d0e deadbeef")
    header = FHDR(
        dev_addr=0x01020304,
        fcnt=65535,
        direction=Direction.UPLINK,
        version=version,
        fopts=bytes(range(15)),
    )
    frame = DataFrame(
        MHDR(MType.UNCONFIRMED_DATA_UP, version=version),
        MACPayload(header),
        bytes.fromhex("deadbeef"),
    )
    assert frame.to_bytes() == wire
    assert DataFrame.from_bytes(wire, version=version) == frame
    # Remove the last option while preserving the full MIC.
    with pytest.raises(FrameLengthError, match="FOpts"):
        DataFrame.from_bytes(wire[:-5] + wire[-4:], version=version)
