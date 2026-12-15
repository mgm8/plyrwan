#
# test_validation.py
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

"""Public error categories and parsing modes across the structural frame API."""

import pytest

from plyrwan.exceptions import (
    FrameLengthError,
    InvalidFieldError,
    InvalidInputTypeError,
    ProtocolError,
    UnsupportedProtocolError,
)
from plyrwan.frames import (
    FHDR,
    MHDR,
    DataFrame,
    JoinAccept,
    JoinRequest,
    PHYPayload,
    ProprietaryFrame,
    RejoinRequest,
)
from plyrwan.protocol import Direction, MType


@pytest.mark.parametrize(
    ("reader", "wire"),
    [
        (PHYPayload.from_bytes, b"\x04" + bytes(22)),
        (JoinRequest.from_bytes, b"\x04" + bytes(22)),
        (JoinAccept.from_bytes, b"\x24" + bytes(16)),
        (RejoinRequest.from_bytes, b"\xc4" + bytes(18)),
        (DataFrame.from_bytes, b"\x44" + bytes(11)),
        (DataFrame.from_bytes, bytes.fromhex("60 00000000 40 0000 deadbeef")),
    ],
)
def test_capture_modes(reader, wire: bytes) -> None:
    """Strict frame readers check reserved bits at the layers they decode."""
    with pytest.raises(InvalidFieldError, match="RFU"):
        reader(wire, version="1.1", strict=True)
    assert reader(wire, version="1.1", strict=False).to_bytes() == wire
    assert reader(wire, version="1.1").to_bytes() == wire


@pytest.mark.parametrize("strict", [False, True])
def test_lengths_and_dispatch(strict: bool) -> None:
    """Both modes require complete fields and a supported frame layout."""
    with pytest.raises(FrameLengthError, match="FOpts"):
        FHDR.from_bytes(
            bytes.fromhex("01020304 01 0000"),
            direction=Direction.UPLINK,
            version="1.1",
            strict=strict,
        )
    with pytest.raises(FrameLengthError, match="MIC"):
        PHYPayload.from_bytes(b"\x40\x01", version="1.1", strict=strict)
    with pytest.raises(UnsupportedProtocolError):
        RejoinRequest.from_bytes(b"\xc0" + bytes(18), version="1.0.4", strict=strict)
    with pytest.raises(FrameLengthError):
        RejoinRequest.from_bytes(b"\xc0\x01" + bytes(17), version="1.1", strict=strict)
    wire = bytes.fromhex("ff abcd")
    assert (
        ProprietaryFrame.from_bytes(wire, version="1.1", strict=strict).to_bytes()
        == wire
    )


@pytest.mark.parametrize(
    ("reader", "wire"),
    [
        (JoinRequest.from_bytes, bytes(23)),
        (JoinAccept.from_bytes, b"\x20" + bytes(16)),
        (RejoinRequest.from_bytes, b"\xc0\x01" + bytes(22)),
        (DataFrame.from_bytes, b"\x40" + bytes(11)),
    ],
)
def test_truncated_prefixes(reader, wire: bytes) -> None:
    """All incomplete prefixes of these fixed or minimum-size frames fail safely."""
    for size in range(len(wire)):
        with pytest.raises(FrameLengthError):
            reader(wire[:size], version="1.1")


def test_safe_errors() -> None:
    """Reject malformed input without echoing payload bytes or arbitrary text."""
    marker = "PRIVATE_PAYLOAD"
    with pytest.raises(FrameLengthError) as malformed:
        JoinRequest.from_bytes(b"\x00" + marker.encode(), version="1.1")
    with pytest.raises(UnsupportedProtocolError) as revision:
        MHDR(0, version=marker)
    with pytest.raises(InvalidInputTypeError) as invalid_type:
        PHYPayload.from_bytes(marker, version="1.1")  # type: ignore[arg-type]
    with pytest.raises(InvalidFieldError) as invalid_field:
        MHDR(MType.JOIN_REQUEST, version="1.1", major=4)
    for error in (
        malformed.value,
        revision.value,
        invalid_type.value,
        invalid_field.value,
    ):
        assert isinstance(error, ProtocolError)
        assert marker not in str(error) and marker.encode().hex() not in str(error)
    assert isinstance(invalid_type.value, TypeError)
    assert all(
        isinstance(exc, ValueError)
        for exc in (malformed.value, revision.value, invalid_field.value)
    )


def test_unreadable_buffer() -> None:
    """Expose a documented error for a released memoryview."""
    view = memoryview(b"\x00")
    view.release()
    with pytest.raises(InvalidInputTypeError):
        MHDR.from_bytes(view, version="1.1")
