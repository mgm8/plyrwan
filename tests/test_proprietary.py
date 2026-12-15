#
# test_proprietary.py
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

"""Wire-level preservation for vendor-defined LoRaWAN frames."""

import pytest

from plyrwan.frames import MHDR, ProprietaryFrame
from plyrwan.protocol import MType, ProtocolVersion


@pytest.mark.parametrize("version", list(ProtocolVersion))
@pytest.mark.parametrize(
    ("header", "body"),
    [(0xE0, b""), (0xFF, b"\x00\x01"), (0xE7, bytes.fromhex("00 01 deadbeef"))],
)
def test_proprietary_frame(version: str, header: int, body: bytes) -> None:
    """Preserve all header bits and the complete body, even for short frames."""
    wire = bytes([header]) + body
    frame = ProprietaryFrame.from_bytes(bytearray(wire), version=version)
    assert frame.mhdr.to_bytes() == bytes([header])
    assert frame.body == body
    assert ProprietaryFrame(frame.mhdr, body).to_bytes() == wire
    assert frame.to_bytes() == wire


def test_wrong_mtype() -> None:
    """Require the proprietary message type on construction and parsing."""
    with pytest.raises(ValueError, match="PROPRIETARY"):
        ProprietaryFrame(MHDR(MType.JOIN_REQUEST, version="1.1"), b"")
    with pytest.raises(ValueError, match="PROPRIETARY"):
        ProprietaryFrame.from_bytes(bytes(23), version="1.1")
