#
# serialization.py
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

"""Lossless representation of complete LoRaWAN frames as bytes, hex, Base64 and JSON."""

import base64
import binascii
import json

from plyrwan.exceptions import (
    FrameLengthError,
    InvalidFieldError,
    InvalidInputTypeError,
)
from plyrwan.frames._wire import _wire_bytes
from plyrwan.frames.data import DataFrame
from plyrwan.frames.header import MHDR
from plyrwan.frames.join import JoinAccept, JoinRequest
from plyrwan.frames.phy import PHYPayload
from plyrwan.frames.proprietary import ProprietaryFrame
from plyrwan.frames.rejoin import RejoinRequest
from plyrwan.protocol import MType

Frame = DataFrame | JoinRequest | JoinAccept | RejoinRequest | ProprietaryFrame
_CODECS: dict[MType, type[Frame]] = {
    MType.JOIN_REQUEST: JoinRequest,
    MType.JOIN_ACCEPT: JoinAccept,
    MType.UNCONFIRMED_DATA_UP: DataFrame,
    MType.UNCONFIRMED_DATA_DOWN: DataFrame,
    MType.CONFIRMED_DATA_UP: DataFrame,
    MType.CONFIRMED_DATA_DOWN: DataFrame,
    MType.REJOIN_REQUEST: RejoinRequest,
    MType.PROPRIETARY: ProprietaryFrame,
}
_JSON_FIELDS = {"lorawan_version", "mtype", "phy_payload_hex"}


def from_bytes(
    data: bytes | bytearray | memoryview, *, version: str, strict: bool = False
) -> Frame:
    """Select the concrete frame codec from the MHDR and caller-supplied revision."""
    wire = _wire_bytes(data)
    if not wire:
        raise FrameLengthError("Missing MHDR")
    header = MHDR.from_bytes(wire[:1], version=version, strict=strict)
    return _CODECS[header._frame_type()].from_bytes(
        wire, version=version, strict=strict
    )


def to_bytes(frame: Frame | PHYPayload) -> bytes:
    """Return all transmitted bytes, including any encrypted or vendor-defined tail."""
    if not isinstance(frame, Frame | PHYPayload):
        raise InvalidInputTypeError("Expected a complete frame")
    return frame.to_bytes()


def to_hex(frame: Frame | PHYPayload) -> str:
    """Encode the complete frame as lowercase hexadecimal without separators."""
    return to_bytes(frame).hex()


def _text(value: str) -> str:
    if not isinstance(value, str):
        raise InvalidInputTypeError("Expected encoded text as a string")
    return value


def from_hex(data: str, *, version: str, strict: bool = False) -> Frame:
    """Decode contiguous hexadecimal digit pairs and parse the resulting frame."""
    try:
        wire = binascii.unhexlify(_text(data))
    except ValueError:
        raise InvalidFieldError("Expected pairs of hexadecimal digits") from None
    return from_bytes(wire, version=version, strict=strict)


def to_base64(frame: Frame | PHYPayload) -> str:
    """Encode a complete frame using the standard padded Base64 alphabet."""
    return base64.b64encode(to_bytes(frame)).decode("ascii")


def from_base64(data: str, *, version: str, strict: bool = False) -> Frame:
    """Decode canonical Base64 and validate the resulting frame."""
    try:
        wire = base64.b64decode(_text(data), validate=True)
    except ValueError:
        raise InvalidFieldError("Invalid Base64 encoding") from None
    if base64.b64encode(wire).decode("ascii") != data:
        raise InvalidFieldError("Invalid Base64 padding")
    return from_bytes(wire, version=version, strict=strict)


def to_json(frame: Frame | PHYPayload) -> str:
    """Serialize only the revision, message type name and complete wire image."""
    encoded = to_hex(frame)
    if isinstance(frame, PHYPayload):
        version, mtype = frame.version, frame.mtype
    else:
        version, mtype = frame.mhdr.version, frame.mhdr._frame_type()
    return json.dumps(
        {"lorawan_version": version, "mtype": mtype.name, "phy_payload_hex": encoded}
    )


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise InvalidFieldError("Duplicate JSON field")
    return fields


def from_json(data: str, *, strict: bool = False) -> Frame:
    """Parse the documented JSON object and verify its type against the MHDR."""
    content = _text(data)
    try:
        fields = json.loads(content, object_pairs_hook=_unique_fields)
    except InvalidFieldError:
        raise
    except (ValueError, RecursionError):
        raise InvalidFieldError("Invalid frame JSON") from None
    if not isinstance(fields, dict) or fields.keys() != _JSON_FIELDS:
        raise InvalidFieldError("Expected lorawan_version, mtype and phy_payload_hex")
    if not all(isinstance(value, str) for value in fields.values()):
        raise InvalidFieldError("Frame JSON fields must be strings")
    if fields["mtype"] not in MType.__members__:
        raise InvalidFieldError("Unknown JSON mtype")
    frame = from_hex(
        fields["phy_payload_hex"], version=fields["lorawan_version"], strict=strict
    )
    if frame.mhdr.mtype.name != fields["mtype"]:
        raise InvalidFieldError("JSON mtype disagrees with MHDR")
    return frame
