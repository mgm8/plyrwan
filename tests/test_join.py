#
# test_join.py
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

"""Join vectors laid out from TS001-1.0.4 §§6.2.5–6 and LoRaWAN 1.1 §6.2."""

from dataclasses import replace

import pytest

from plyrwan.frames import MHDR, JoinAccept, JoinAcceptPayload, JoinRequest
from plyrwan.protocol import MType, ProtocolVersion

REQUEST = bytes.fromhex("00 0807060504030201 8877665544332211 3412 aabbccdd")
MIC = bytes.fromhex("aabbccdd")
CF_LIST = bytes(range(16))


@pytest.mark.parametrize("version", list(ProtocolVersion))
def test_request_vector(version: str) -> None:
    """Check all fields against a fixed wire image with asymmetric octets."""
    request = JoinRequest(
        MHDR(MType.JOIN_REQUEST, version=version),
        0x0102030405060708,
        0x1122334455667788,
        0x1234,
        MIC,
    )
    assert request.to_bytes() == REQUEST
    assert JoinRequest.from_bytes(memoryview(REQUEST), version=version) == request


@pytest.mark.parametrize("version", list(ProtocolVersion))
@pytest.mark.parametrize("size", [16, 32])
def test_encrypted_accept(version: str, size: int) -> None:
    """Preserve the complete encrypted block, including its final four octets."""
    body = bytes(range(size))
    wire = b"\x20" + body
    frame = JoinAccept.from_bytes(bytearray(wire), version=version)
    assert frame == JoinAccept(MHDR(MType.JOIN_ACCEPT, version=version), body)
    assert frame.ciphertext == body
    assert frame.to_bytes() == wire


@pytest.mark.parametrize(
    ("version", "settings", "opt_neg"),
    [("1.0.4", 0x25, None), ("1.1", 0x25, False), ("1.1", 0xA5, True)],
)
@pytest.mark.parametrize("cf_list", [b"", CF_LIST])
def test_plaintext_vector(
    version: str, settings: int, opt_neg: bool | None, cf_list: bytes
) -> None:
    """Check field boundaries, version-specific DLSettings and both CFList sizes."""
    wire = bytes.fromhex("030201 665544 efcdab89") + bytes([settings, 3]) + cf_list
    payload = JoinAcceptPayload(
        version=version,
        join_nonce=0x010203,
        net_id=0x445566,
        dev_addr=0x89ABCDEF,
        dl_settings=settings,
        rx_delay=3,
        cf_list=cf_list,
    )
    assert payload.to_bytes() == wire
    assert JoinAcceptPayload.from_bytes(wire, version=version) == payload
    assert payload.opt_neg is opt_neg
    assert (payload.rx1_dr_offset, payload.rx2_data_rate) == (2, 5)


@pytest.mark.parametrize(
    "wire", [REQUEST[:12], REQUEST[:-1], REQUEST + b"\0", b"\x20" + bytes(16)]
)
def test_invalid_request(wire: bytes) -> None:
    """Reject invalid request lengths and a complete frame of another type."""
    with pytest.raises(ValueError):
        JoinRequest.from_bytes(wire, version="1.1")


@pytest.mark.parametrize(
    "wire", [b"\x20" + bytes(n) for n in (15, 17, 31, 33)] + [REQUEST]
)
def test_invalid_accept(wire: bytes) -> None:
    """Reject incomplete or oversized ciphertext and an unexpected message type."""
    with pytest.raises(ValueError):
        JoinAccept.from_bytes(wire, version="1.0.4")


@pytest.mark.parametrize("size", [11, 13, 16, 27, 29, 32])
def test_invalid_plaintext(size: int) -> None:
    """Reject partial fields, partial CFLists and buffers including the MIC."""
    with pytest.raises(ValueError):
        JoinAcceptPayload.from_bytes(bytes(size), version="1.1")


def test_invalid_components() -> None:
    """Reject values that would overflow fields or conflict with the revision."""
    req = JoinRequest.from_bytes(REQUEST, version="1.0.4")
    with pytest.raises(ValueError):
        replace(req, join_eui=2**64)
    with pytest.raises(ValueError):
        replace(req, dev_eui=-1)
    with pytest.raises(ValueError):
        replace(req, dev_nonce=65536)
    with pytest.raises(ValueError):
        replace(req, mic=MIC[:-1])
    with pytest.raises(ValueError):
        JoinAccept(req.mhdr, bytes(16))
    payload = JoinAcceptPayload.from_bytes(bytes(12), version="1.0.4")
    with pytest.raises(ValueError):
        replace(payload, join_nonce=2**24)
    with pytest.raises(ValueError):
        replace(payload, net_id=-1)
    with pytest.raises(ValueError):
        replace(payload, dev_addr=2**32)
    with pytest.raises(ValueError):
        replace(payload, dl_settings=0x80)
    with pytest.raises(ValueError):
        replace(payload, rx_delay=0x10)
    with pytest.raises(ValueError):
        replace(payload, cf_list=bytes(15))


def test_published_join_accept() -> None:
    """Keep the entire published ciphertext, including the encrypted MIC."""
    # brocaar/lorawan phypayload_test.go, encrypted Join Accept vector.
    # https://github.com/brocaar/lorawan/blob/master/phypayload_test.go
    wire = bytes.fromhex("20493eeb51fba2116f810edb3742975142")
    frame = JoinAccept(
        MHDR(MType.JOIN_ACCEPT, version="1.0.4"),
        bytes.fromhex("493eeb51fba2116f810edb3742975142"),
    )
    assert frame.to_bytes() == wire
    assert JoinAccept.from_bytes(wire, version="1.0.4") == frame
