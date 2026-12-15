#
# test_serialization.py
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

"""Public frame conversions against fixed wire and OpenSSL Base64 vectors."""

import json

import pytest

from plyrwan.exceptions import (
    FrameLengthError,
    InvalidFieldError,
    InvalidInputTypeError,
    UnsupportedProtocolError,
)
from plyrwan.frames import (
    DataFrame,
    JoinAccept,
    JoinRequest,
    PHYPayload,
    ProprietaryFrame,
    RejoinRequest,
    serialization,
)
from plyrwan.protocol import MType, ProtocolVersion

# Wire vectors from the individual codec tests. Base64 strings were independently
# encoded with openssl base64 -A. The confirmed downlink includes captured RFU bits.
VECTORS = [
    (
        JoinRequest,
        MType.JOIN_REQUEST,
        "00080706050403020188776655443322113412aabbccdd",
        "AAgHBgUEAwIBiHdmVUQzIhE0Eqq7zN0=",
    ),
    (
        JoinAccept,
        MType.JOIN_ACCEPT,
        "20000102030405060708090a0b0c0d0e0f",
        "IAABAgMEBQYHCAkKCwwNDg8=",
    ),
    (
        JoinAccept,
        MType.JOIN_ACCEPT,
        "20000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f",
        "IAABAgMEBQYHCAkKCwwNDg8QERITFBUWFxgZGhscHR4f",
    ),
    (
        DataFrame,
        MType.UNCONFIRMED_DATA_UP,
        "40f17dbe4900020001954378762b11ff0d",
        "QPF9vkkAAgABlUN4disR/w0=",
    ),
    (
        DataFrame,
        MType.UNCONFIRMED_DATA_DOWN,
        "6078563412323412aabb02fe0001020304",
        "YHhWNBIyNBKquwL+AAECAwQ=",
    ),
    (
        DataFrame,
        MType.CONFIRMED_DATA_UP,
        "807856341210341201020304",
        "gHhWNBIQNBIBAgME",
    ),
    (
        DataFrame,
        MType.CONFIRMED_DATA_DOWN,
        "ac785634125234128aee01007f01020304",
        "rHhWNBJSNBKK7gEAfwECAwQ=",
    ),
    (ProprietaryFrame, MType.PROPRIETARY, "ff1234", "/xI0"),
    (
        RejoinRequest,
        MType.REJOIN_REQUEST,
        "c0005634128877665544332211cdabaabbccdd",
        "wABWNBKId2ZVRDMiEc2rqrvM3Q==",
    ),
    (
        RejoinRequest,
        MType.REJOIN_REQUEST,
        "c0010807060504030201100f0e0d0c0b0a09db00eac31072",
        "wAEIBwYFBAMCARAPDg0MCwoJ2wDqwxBy",
    ),
    (
        RejoinRequest,
        MType.REJOIN_REQUEST,
        "c0020302010807060504030201db003c8642ae",
        "wAIDAgEIBwYFBAMCAdsAPIZCrg==",
    ),
]


@pytest.mark.parametrize(("codec", "mtype", "hex_text", "b64"), VECTORS)
@pytest.mark.parametrize("version", list(ProtocolVersion))
def test_frame_representations(
    codec, mtype: MType, hex_text: str, b64: str, version: str
) -> None:
    """Import and export each supported revision and complete frame layout."""
    wire = bytes.fromhex(hex_text)
    fields = {
        "lorawan_version": version,
        "mtype": mtype.name,
        "phy_payload_hex": hex_text,
    }
    if codec is RejoinRequest and version == "1.0.4":
        with pytest.raises(UnsupportedProtocolError):
            serialization.from_json(json.dumps(fields))
        return
    frame = codec.from_bytes(wire, version=version)
    assert serialization.from_bytes(memoryview(wire), version=version) == frame
    assert serialization.from_hex(hex_text.upper(), version=version) == frame
    assert serialization.from_base64(b64, version=version) == frame
    assert serialization.from_json(json.dumps(fields)) == frame
    for source in (frame, PHYPayload.from_bytes(wire, version=version)):
        assert serialization.to_bytes(source) == wire
        assert serialization.to_hex(source) == hex_text
        assert serialization.to_base64(source) == b64
        assert json.loads(serialization.to_json(source)) == fields


@pytest.mark.parametrize("data", ["abc", "ff 12", "ff\n", "0x12", "PRIVATE", "é0"])
def test_invalid_hex(data: str) -> None:
    """Reject malformed text without echoing the input."""
    with pytest.raises(InvalidFieldError) as error:
        serialization.from_hex(data, version="1.1")
    assert data not in str(error.value)


@pytest.mark.parametrize(
    "data", ["_xI0", "/x I0", "/xI0=", "/x==", "/w", "é===", "!!!!"]
)
def test_invalid_base64(data: str) -> None:
    """Reject invalid alphabets, noncanonical pad bits and misplaced padding."""
    with pytest.raises(InvalidFieldError):
        serialization.from_base64(data, version="1.1")


@pytest.mark.parametrize(
    "text",
    [
        "{",
        "[]",
        "{}",
        '{"mtype":"PRIVATE","mtype":"PRIVATE"}',
        '{"mtype":"PROPRIETARY","lorawan_version":"1.1","phy_payload_hex":42}',
        '{"mtype":"PROPRIETARY","lorawan_version":"1.1","phy_payload_hex":"ff","PRIVATE":4}',
        '{"mtype":"JOIN_ACCEPT","lorawan_version":"1.1","phy_payload_hex":"ff"}',
        '{"mtype":"PRIVATE","lorawan_version":"1.1","phy_payload_hex":"ff"}',
        '{"mtype":"PROPRIETARY","lorawan_version":"1.1","phy_payload_hex":"xyz"}',
    ],
)
def test_invalid_json(text: str) -> None:
    """Reject invalid schemas, duplicate fields and metadata inconsistent with MHDR."""
    with pytest.raises(InvalidFieldError) as error:
        serialization.from_json(text)
    assert "PRIVATE" not in str(error.value)


def test_protocol_and_argument_errors() -> None:
    """Preserve the distinction between representation, argument and wire failures."""
    with pytest.raises(FrameLengthError):
        serialization.from_base64("QA==", version="1.1")
    with pytest.raises(InvalidInputTypeError):
        serialization.from_hex(b"ff", version="1.1")  # type: ignore[arg-type]
    with pytest.raises(UnsupportedProtocolError):
        serialization.from_json(
            '{"mtype":"PROPRIETARY","lorawan_version":"2","phy_payload_hex":"ff"}'
        )
    with pytest.raises(InvalidInputTypeError):
        serialization.to_json(b"PRIVATE")  # type: ignore[arg-type]


def test_strict_inner_validation() -> None:
    """Pass strict mode into the typed data codec, including downlink FCtrl."""
    frame = serialization.from_hex("6001020304400000deadbeef", version="1.1")
    for reader, text in (
        (serialization.from_hex, serialization.to_hex(frame)),
        (serialization.from_base64, serialization.to_base64(frame)),
    ):
        with pytest.raises(InvalidFieldError, match="FCtrl"):
            reader(text, version="1.1", strict=True)
    with pytest.raises(InvalidFieldError, match="FCtrl"):
        serialization.from_json(serialization.to_json(frame), strict=True)
