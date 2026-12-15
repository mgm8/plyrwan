#
# protocol.py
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

"""LoRaWAN 1.0.4 and 1.1 wire-field definitions."""

from enum import Enum, IntEnum, StrEnum

from plyrwan.exceptions import (
    InvalidFieldError,
    InvalidInputTypeError,
    UnsupportedProtocolError,
)


class ProtocolVersion(StrEnum):
    """LoRaWAN L2 revision selected by the caller."""

    V1_0_4 = "1.0.4"
    V1_1 = "1.1"

    @classmethod
    def _missing_(cls, value: object) -> None:
        if not isinstance(value, str):
            raise InvalidInputTypeError("Protocol revision must be a string")
        raise UnsupportedProtocolError("Supported LoRaWAN revisions are 1.0.4 and 1.1")


class Major(IntEnum):
    """Two low bits of MHDR (LoRaWAN 1.0.4 and 1.1, section 4.2.2)."""

    R1 = 0
    RFU_1 = 1
    RFU_2 = 2
    RFU_3 = 3


class Direction(IntEnum):
    """Dir field in data-frame cryptography (section 4.3.3 in both revisions)."""

    UPLINK = 0
    DOWNLINK = 1


class MType(IntEnum):
    """Assigned MHDR message types across revisions (section 4.2.1)."""

    JOIN_REQUEST = 0
    JOIN_ACCEPT = 1
    UNCONFIRMED_DATA_UP = 2
    UNCONFIRMED_DATA_DOWN = 3
    CONFIRMED_DATA_UP = 4
    CONFIRMED_DATA_DOWN = 5
    REJOIN_REQUEST = 6
    PROPRIETARY = 7


class ReservedMType(Enum):
    """Unassigned message type in the selected revision."""

    RFU = 6


# On-wire field sizes in octets (sections 4.1 and 4.3).
MHDR_SIZE = 1
MIC_SIZE = 4
DEV_ADDR_SIZE = 4
FCTRL_SIZE = 1
FCNT_SIZE = 2
FPORT_SIZE = 1
MAX_FOPTS_SIZE = 15
MIN_FHDR_SIZE = DEV_ADDR_SIZE + FCTRL_SIZE + FCNT_SIZE


def resolve_mtype(value: int, version: str) -> MType | ReservedMType:
    """Interpret the three MHDR type bits using the caller's LoRaWAN revision."""
    revision = ProtocolVersion(version)
    if isinstance(value, bool) or not isinstance(value, int):
        raise InvalidInputTypeError("MType must be an integer")
    if not 0 <= value <= 7:
        raise InvalidFieldError("MType must fit in three bits")
    message_type = MType(value)
    if revision is ProtocolVersion.V1_0_4 and message_type is MType.REJOIN_REQUEST:
        return ReservedMType.RFU
    return message_type
