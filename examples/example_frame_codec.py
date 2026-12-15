#
# example_frame_codec.py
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

"""Build and inspect the published lora-packet README uplink without hardware."""

from plyrwan.frames import FHDR, MHDR, DataFrame, MACPayload
from plyrwan.protocol import Direction, MType


def main() -> None:
    """Compare the constructed uplink with the reference and inspect its fields."""
    version = "1.0.4"
    header = FHDR(
        dev_addr=0x49BE7DF1, fcnt=2, direction=Direction.UPLINK, version=version
    )
    frame = DataFrame(
        MHDR(MType.UNCONFIRMED_DATA_UP, version=version),
        MACPayload(header, fport=1, frm_payload=bytes.fromhex("95437876")),
        mic=bytes.fromhex("2b11ff0d"),
    )
    # https://github.com/anthonykirby/lora-packet#readme
    expected = bytes.fromhex("40f17dbe4900020001954378762b11ff0d")
    wire = frame.to_bytes()
    assert wire == expected
    decoded = DataFrame.from_bytes(wire, version=version, strict=True)
    payload = decoded.mac_payload
    assert (payload.fhdr.dev_addr, payload.fhdr.fcnt, payload.fport) == (
        0x49BE7DF1,
        2,
        1,
    )
    print(wire.hex())
    print(
        f"DevAddr=0x{payload.fhdr.dev_addr:08x} FCnt={payload.fhdr.fcnt} "
        f"FPort={payload.fport}"
    )


if __name__ == "__main__":
    main()
