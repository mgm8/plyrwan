#
# test_phy.py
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

"""Exercise the public PHYPayload codec without keys or radio hardware."""

import pytest

from plyrwan.frames import PHYPayload
from plyrwan.protocol import MType, ProtocolVersion

# Published lora-packet README decoder example, including its ciphertext and MIC:
# https://github.com/anthonykirby/lora-packet#readme
UPLINK = bytes.fromhex("40f17dbe4900020001954378762b11ff0d")
MAC_PAYLOAD = bytes.fromhex("f17dbe490002000195437876")
MIC = bytes.fromhex("2b11ff0d")


def test_published_uplink() -> None:
    """Check independent wire and component expectations in both directions."""
    frame = PHYPayload.from_bytes(UPLINK, version="1.0.4")
    assert frame.mhdr == 0x40
    assert frame.mtype is MType.UNCONFIRMED_DATA_UP
    assert frame.version is ProtocolVersion.V1_0_4
    assert frame.body == MAC_PAYLOAD
    assert frame.mic == MIC
    assert PHYPayload(0x40, MAC_PAYLOAD, MIC, version="1.0.4").to_bytes() == UPLINK


@pytest.mark.parametrize(
    ("header", "mtype", "body", "mic"),
    [
        (0x00, MType.JOIN_REQUEST, bytes(range(18)), MIC),
        (0x20, MType.JOIN_ACCEPT, bytes(range(16)), None),
        (0x20, MType.JOIN_ACCEPT, bytes(range(32)), None),
        (0x40, MType.UNCONFIRMED_DATA_UP, MAC_PAYLOAD, MIC),
        (0x60, MType.UNCONFIRMED_DATA_DOWN, MAC_PAYLOAD, MIC),
        (0x80, MType.CONFIRMED_DATA_UP, MAC_PAYLOAD, MIC),
        (0xA0, MType.CONFIRMED_DATA_DOWN, MAC_PAYLOAD, MIC),
        (0xE0, MType.PROPRIETARY, b"\x01", None),
        (0xFF, MType.PROPRIETARY, bytes(range(8)), None),
    ],
)
@pytest.mark.parametrize("version", list(ProtocolVersion))
def test_frame_envelopes(
    header: int, mtype: MType, body: bytes, mic: bytes | None, version: ProtocolVersion
) -> None:
    """Preserve the visible MIC or complete opaque tail per message type."""
    wire = bytes([header]) + body + (mic or b"")
    frame = PHYPayload.from_bytes(wire, version=version)
    assert frame.mtype is mtype
    assert (frame.mhdr, frame.body, frame.mic) == (header, body, mic)
    assert frame.to_bytes() == wire


@pytest.mark.parametrize("body", [bytes(14), b"\x01" + bytes(18)])
def test_revision_specific_rejoin(body: bytes) -> None:
    """Resolve the same 0xC0 header differently across revisions."""
    wire = b"\xc0" + body + MIC
    frame = PHYPayload.from_bytes(wire, version="1.1")
    assert frame.mtype is MType.REJOIN_REQUEST
    assert frame.body == body and frame.mic == MIC
    assert frame.to_bytes() == wire
    with pytest.raises(ValueError, match="Reserved MType"):
        PHYPayload.from_bytes(wire, version="1.0.4")


@pytest.mark.parametrize(
    "wire",
    [
        b"",
        UPLINK[:4],
        b"\x40" + bytes(6) + MIC,
        b"\x00" + bytes(17) + MIC,
        b"\x20" + bytes(15),
        b"\xc0" + bytes(13) + MIC,
        b"\x41" + MAC_PAYLOAD + MIC,
    ],
)
def test_invalid_envelope(wire: bytes) -> None:
    """Reject missing header, truncated envelopes, and unknown standard Major."""
    with pytest.raises(ValueError):
        PHYPayload.from_bytes(wire, version="1.1")


def test_invalid_components() -> None:
    """Reject unsupported revision, invalid header, and misplaced MIC."""
    with pytest.raises(ValueError):
        PHYPayload.from_bytes(UPLINK, version="1.0.3")
    with pytest.raises(ValueError):
        PHYPayload(256, MAC_PAYLOAD, MIC, version="1.1")
    with pytest.raises(TypeError):
        PHYPayload(True, MAC_PAYLOAD, MIC, version="1.1")
    with pytest.raises(ValueError):
        PHYPayload(0x40, MAC_PAYLOAD, MIC[:3], version="1.1")
    with pytest.raises(ValueError):
        PHYPayload(0x20, bytes(16), MIC, version="1.1")
    with pytest.raises(TypeError):
        PHYPayload.from_bytes(42, version="1.1")  # type: ignore[arg-type]


def test_mutable_input_snapshot() -> None:
    """Both entry points own their bytes after construction."""
    wire = bytearray(UPLINK)
    view = memoryview(wire)
    frames = [
        PHYPayload.from_bytes(wire, version="1.1"),
        PHYPayload.from_bytes(view, version="1.1"),
        PHYPayload(view[0], view[1:-4], view[-4:], version="1.1"),
    ]
    wire[:] = bytes(len(wire))
    assert all(frame.to_bytes() == UPLINK for frame in frames)
