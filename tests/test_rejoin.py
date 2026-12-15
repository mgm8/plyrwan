#
# test_rejoin.py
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

"""Rejoin Request wire vectors, LoRaWAN 1.1 §§6.2.4.1–6.2.4.2."""

from dataclasses import replace

import pytest

from plyrwan.frames import MHDR, RejoinRequest
from plyrwan.protocol import MType

HEADER = MHDR(MType.REJOIN_REQUEST, version="1.1")
# Type 0 uses hand-laid fields and a sample MIC. Types 1 and 2 are published
# TestPHYPayloadRejoinRequest vectors from brocaar/lorawan:
# https://github.com/brocaar/lorawan/blob/master/phypayload_test.go
TYPE0 = bytes.fromhex("c0 00 563412 8877665544332211 cdab aabbccdd")
TYPE1 = bytes.fromhex("c0 01 0807060504030201 100f0e0d0c0b0a09 db00 eac31072")
TYPE2 = bytes.fromhex("c0 02 030201 0807060504030201 db00 3c8642ae")


@pytest.mark.parametrize(
    ("frame", "wire"),
    [
        (
            RejoinRequest(
                mhdr=HEADER,
                rejoin_type=0,
                net_id=0x123456,
                dev_eui=0x1122334455667788,
                rj_count=0xABCD,
                mic=bytes.fromhex("aabbccdd"),
            ),
            TYPE0,
        ),
        (
            RejoinRequest(
                mhdr=HEADER,
                rejoin_type=1,
                join_eui=0x0102030405060708,
                dev_eui=0x090A0B0C0D0E0F10,
                rj_count=219,
                mic=bytes.fromhex("eac31072"),
            ),
            TYPE1,
        ),
        (
            RejoinRequest(
                mhdr=HEADER,
                rejoin_type=2,
                net_id=0x010203,
                dev_eui=0x0102030405060708,
                rj_count=219,
                mic=bytes.fromhex("3c8642ae"),
            ),
            TYPE2,
        ),
    ],
)
def test_wire_vectors(frame: RejoinRequest, wire: bytes) -> None:
    """Validate independent byte and field expectations for each subtype."""
    assert frame.to_bytes() == wire
    assert RejoinRequest.from_bytes(memoryview(wire), version="1.1") == frame


@pytest.mark.parametrize(
    ("wire", "error"),
    [
        (b"\xc0\x01" + TYPE0[2:], "length"),
        (b"\xc0\x00" + TYPE1[2:], "length"),
        (b"\xc0\x02" + TYPE1[2:], "length"),
        (b"\xc0\x03" + TYPE0[2:], "Unsupported RejoinType"),
        (TYPE2[:11], "octet"),
        (TYPE1[:-1], "octet"),
        (b"\xff", "REJOIN_REQUEST"),
    ],
)
def test_invalid_rejoin(wire: bytes, error: str) -> None:
    """Reject malformed frames, including a valid size for a different subtype."""
    with pytest.raises(ValueError, match=error):
        RejoinRequest.from_bytes(wire, version="1.1")


def test_revision() -> None:
    """Reject Rejoin in the revision where MType 6 is reserved."""
    with pytest.raises(ValueError, match="Reserved MType"):
        RejoinRequest.from_bytes(TYPE0, version="1.0.4")


def test_invalid_fields() -> None:
    """Reject conflicting identifiers and values outside the wire widths."""
    short = RejoinRequest.from_bytes(TYPE0, version="1.1")
    long = RejoinRequest.from_bytes(TYPE1, version="1.1")
    with pytest.raises(ValueError, match="NetID"):
        replace(short, net_id=None)
    with pytest.raises(ValueError, match="NetID"):
        replace(short, net_id=1 << 24)
    with pytest.raises(ValueError, match="JoinEUI"):
        replace(long, net_id=1)
    with pytest.raises(ValueError, match="JoinEUI"):
        replace(long, join_eui=1 << 64)
    with pytest.raises(ValueError, match="DevEUI"):
        replace(short, dev_eui=-1)
    with pytest.raises(ValueError, match="RJcount"):
        replace(long, rj_count=65536)
    with pytest.raises(ValueError, match="MIC"):
        replace(long, mic=bytes(3))
    with pytest.raises(ValueError, match="Unsupported RejoinType"):
        replace(long, rejoin_type=255)
