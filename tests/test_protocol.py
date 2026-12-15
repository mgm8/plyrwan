#
# test_protocol.py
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

"""Check LoRaWAN protocol identifiers against the wire-format tables."""

import pytest

from plyrwan import protocol
from plyrwan.exceptions import UnsupportedProtocolError
from plyrwan.protocol import (
    Direction,
    Major,
    MType,
    ProtocolVersion,
    ReservedMType,
    resolve_mtype,
)


@pytest.mark.parametrize(
    ("bits", "v104", "v11"),
    [
        (0, MType.JOIN_REQUEST, MType.JOIN_REQUEST),
        (1, MType.JOIN_ACCEPT, MType.JOIN_ACCEPT),
        (2, MType.UNCONFIRMED_DATA_UP, MType.UNCONFIRMED_DATA_UP),
        (3, MType.UNCONFIRMED_DATA_DOWN, MType.UNCONFIRMED_DATA_DOWN),
        (4, MType.CONFIRMED_DATA_UP, MType.CONFIRMED_DATA_UP),
        (5, MType.CONFIRMED_DATA_DOWN, MType.CONFIRMED_DATA_DOWN),
        (6, ReservedMType.RFU, MType.REJOIN_REQUEST),
        (7, MType.PROPRIETARY, MType.PROPRIETARY),
    ],
)
def test_mtype(bits: int, v104: MType | ReservedMType, v11: MType) -> None:
    """Use TS001-1.0.4 table 4 and LoRaWAN 1.1 table 1 as independent vectors."""
    assert resolve_mtype(bits, "1.0.4") is v104
    assert resolve_mtype(bits, ProtocolVersion.V1_1) is v11
    assert v104.value == v11.value == bits


def test_protocol_versions() -> None:
    """Require the exact revision identifier even for common message types."""
    assert ProtocolVersion("1.0.4") is ProtocolVersion.V1_0_4
    assert ProtocolVersion("1.1") is ProtocolVersion.V1_1
    with pytest.raises(UnsupportedProtocolError):
        resolve_mtype(0, "1.0.3")


@pytest.mark.parametrize("value", [-1, 8, 0xC0])
def test_out_of_range_mtype(value: int) -> None:
    """Reject values outside the three-bit field, including a full rejoin MHDR."""
    with pytest.raises(ValueError):
        resolve_mtype(value, "1.1")


def test_boolean_mtype() -> None:
    """Reject a boolean even though Python treats it as an integer."""
    with pytest.raises(TypeError):
        resolve_mtype(True, "1.1")


def test_major_and_direction() -> None:
    """Check all Major and Dir values in sections 4.2.2 and 4.3.3."""
    assert [Major(i) for i in range(4)] == [
        Major.R1,
        Major.RFU_1,
        Major.RFU_2,
        Major.RFU_3,
    ]
    assert Direction(0) is Direction.UPLINK
    assert Direction(1) is Direction.DOWNLINK


def test_field_sizes() -> None:
    """Check transmitted widths in sections 4.1 and 4.3, including truncated FCnt."""
    assert protocol.MHDR_SIZE == 1
    assert protocol.MIC_SIZE == 4
    assert protocol.DEV_ADDR_SIZE == 4
    assert protocol.FCTRL_SIZE == 1
    assert protocol.FCNT_SIZE == 2
    assert protocol.FPORT_SIZE == 1
    assert protocol.MAX_FOPTS_SIZE == 15
