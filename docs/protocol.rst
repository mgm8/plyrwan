LoRaWAN core
============

Protocol identifiers
--------------------

Use ``plyrwan.protocol`` to interpret wire fields for LoRaWAN 1.0.4 and 1.1.
Select the exact L2 revision from the device or session configuration. Both
revisions use ``Major.R1`` in the low two MHDR bits. An unsupported revision,
including an earlier 1.0.x release, raises ``ValueError``.

Pass the upper three MHDR bits to ``resolve_mtype(value, version)``.
For example, the same header has two interpretations:

>>> from plyrwan.protocol import MType, ProtocolVersion, ReservedMType, resolve_mtype
>>> mhdr = bytes.fromhex("c0")
>>> bits = mhdr[0] >> 5
>>> resolve_mtype(bits, ProtocolVersion.V1_0_4) is ReservedMType.RFU
True
>>> resolve_mtype(bits, "1.1") is MType.REJOIN_REQUEST
True

The result's ``.value`` preserves the three-bit integer in both cases.
Values outside 0 through 7 raise ``ValueError``. The assignments follow
section 4.2 of the `LoRaWAN 1.0.4 specification
<https://read.uberflip.com/i/1428395-ts001-1-0-4-lorawan-l2-1-0-4-specification/15>`_
and the `LoRaWAN 1.1 specification
<https://read.uberflip.com/i/1428365-lorawan-specification-v1-1/16>`_.

``Major`` represents all four bit patterns, including ``RFU_1`` through
``RFU_3``. ``Direction.UPLINK`` and ``Direction.DOWNLINK`` provide the Dir
values used in data-frame cryptography. ``MHDR_SIZE``, ``MIC_SIZE``,
``DEV_ADDR_SIZE``, ``FCTRL_SIZE``, ``FCNT_SIZE``, and ``FPORT_SIZE`` give
transmitted widths in octets. ``MAX_FOPTS_SIZE`` is the maximum length of
the variable FOpts field.

MAC header
----------

Use ``plyrwan.frames.MHDR`` to construct a header from its fields or inspect
exactly one wire octet. Both entry points require the L2 revision. Bits 7–5
carry the message type, bits 4–2 carry RFU, and bits 1–0 carry Major.

>>> from plyrwan.frames import MHDR
>>> MHDR(MType.UNCONFIRMED_DATA_UP, version="1.0.4").to_bytes().hex()
'40'
>>> header = MHDR.from_bytes(bytes.fromhex("54"), version="1.0.4", strict=False)
>>> header.mtype.name, header.rfu, header.major.name, header.to_bytes().hex()
('UNCONFIRMED_DATA_UP', 5, 'R1', '54')

Construction and parsing default to strict validation. For standard headers,
a reserved message type, nonzero RFU, or unsupported Major raises
``ValueError``. Use ``strict=False`` for capture inspection: this exposes
reserved values and preserves all eight bits. For example, inspecting
``0xc0`` yields ``ReservedMType.RFU`` in 1.0.4 and ``MType.REJOIN_REQUEST``
in 1.1. Proprietary headers retain their five low bits in either mode.
Field widths, input length, and protocol revision are checked in both modes.
``from_bytes()`` accepts ``bytes``, ``bytearray``, and ``memoryview``.

Frames
------

Use ``plyrwan.frames.PHYPayload`` to inspect the outer structure of a complete
wire frame or construct one from its components. Supply the device or session
revision on both paths. For example, inspect the published
`lora-packet uplink <https://github.com/anthonykirby/lora-packet#readme>`_:

>>> from plyrwan.frames import PHYPayload
>>> wire = bytes.fromhex("40f17dbe4900020001954378762b11ff0d")
>>> frame = PHYPayload.from_bytes(wire, version="1.0.4")
>>> frame.mtype.name, frame.mhdr, frame.body.hex(), frame.mic.hex()
('UNCONFIRMED_DATA_UP', 64, 'f17dbe490002000195437876', '2b11ff0d')
>>> PHYPayload(frame.mhdr, frame.body, frame.mic, version=frame.version).to_bytes() == wire
True

The immutable frame stores the original MHDR octet as an integer. The parser
accepts ``bytes``, ``bytearray``, and ``memoryview``. The constructor accepts
the same input types for the body and optional MIC. Data, Join Request, and
LoRaWAN 1.1 Rejoin Request frames expose the final four octets as ``mic``.
For an encrypted Join Accept the MIC is inside the ciphertext, so ``body``
holds the entire encrypted block and ``mic`` is ``None``. Proprietary frames
also use ``mic=None`` and retain all vendor bytes after the header.

Parsing checks the outer lengths and requires Major R1 for standard frames.
Reserved MType, unsupported revisions, and invalid envelope lengths raise
``ValueError``. Invalid input types raise ``TypeError``. The original RFU
bits are preserved. Use the data codecs below to inspect a data-frame body. This structural check requires no keys and leaves the MIC
unverified, including when a frame is constructed from components.

Data-frame header and MACPayload
--------------------------------

Use ``MACPayload.from_bytes()`` on the data frame above. Supply the direction
from its message type and the session revision. Both LoRaWAN 1.0.4 and 1.1
use the field layout in section 4.3 of their respective specifications.

>>> from plyrwan.frames import FHDR, MACPayload
>>> from plyrwan.protocol import Direction
>>> payload = MACPayload.from_bytes(frame.body, direction=Direction.UPLINK, version=frame.version)
>>> hex(payload.fhdr.dev_addr), payload.fhdr.fcnt, payload.fport, payload.frm_payload.hex()
('0x49be7df1', 2, 1, '95437876')
>>> header = FHDR(dev_addr=0x49be7df1, fcnt=2, direction=Direction.UPLINK, version="1.0.4")
>>> MACPayload(header, 1, bytes.fromhex("95437876")).to_bytes() == frame.body
True

``FHDR.from_bytes()`` accepts exactly one header. It reads DevAddr and the
16-bit transmitted FCnt in little-endian order. Both parsers accept bytes,
bytearray, or memoryview. The immutable header exposes ``fctrl``, ``fopts_len``,
``fopts``, and individual flags. Set ``adr`` and ``ack`` in either direction,
``adr_ack_req`` and ``class_b`` on uplinks, and ``f_pending`` on downlinks.
New downlinks set the reserved bit to zero. A received downlink preserves
that bit when serialized. Construction derives FOptsLen from up to 15 FOpts
octets; decoding checks that the declared options fit in the input.

An absent FPort is represented by ``None``. An explicit port is preserved
even if no payload octets follow. A nonempty FRMPayload requires a port.
Port zero carries MAC commands and is invalid with nonempty FOpts.
Both FOpts and FRMPayload retain their transmitted bytes. Session counter
reconstruction, decryption, and command interpretation require additional
context outside these codecs.

Complete data frames
--------------------

Use ``DataFrame.from_bytes(wire, version=...)`` for confirmed and unconfirmed
uplinks and downlinks. It takes the direction from the MHDR message type and
uses it to interpret FCtrl. The revision comes from the device or session.

>>> from plyrwan.frames import DataFrame
>>> uplink = DataFrame.from_bytes(bytes.fromhex("40f17dbe4900020001954378762b11ff0d"), version="1.0.4")
>>> uplink.direction.name, uplink.confirmed, uplink.mac_payload.fport
('UPLINK', False, 1)

To build a frame, supply an MHDR, a MACPayload and the four wire MIC octets.
The MHDR and FHDR must agree on revision and direction. In this structural
example the confirmed downlink requests acknowledgment, while its own ACK bit
is clear. The MIC is an example value.

>>> mhdr = MHDR(MType.CONFIRMED_DATA_DOWN, version="1.1")
>>> fhdr = FHDR(dev_addr=0x12345678, fcnt=0x1234, direction=Direction.DOWNLINK, version="1.1")
>>> downlink = DataFrame(mhdr, MACPayload(fhdr), bytes.fromhex("01020304"))
>>> downlink.confirmed, downlink.mac_payload.fhdr.ack, downlink.to_bytes().hex()
(True, False, 'a07856341200341201020304')

Parsing preserves ciphertext and the supplied MIC. Structural validation
requires no keys and leaves authentication to the caller. Invalid frame
types, inconsistent components, and truncated fields raise ``ValueError``.

Join Request and Join Accept
----------------------------

Supply the revision explicitly when decoding a join frame. In LoRaWAN 1.0.4
and 1.1, the Join Request carries JoinEUI (historically AppEUI), DevEUI and
DevNonce in little-endian order. Supply the four MIC octets in wire order.
These codecs preserve the MIC and leave verification to the caller.

>>> from plyrwan.frames import JoinRequest, JoinAccept, JoinAcceptPayload
>>> request = JoinRequest(MHDR(MType.JOIN_REQUEST, version="1.0.4"),
...                       0x0102030405060708, 0x1122334455667788,
...                       0x1234, bytes.fromhex("aabbccdd"))
>>> request.to_bytes().hex()
'00080706050403020188776655443322113412aabbccdd'
>>> JoinRequest.from_bytes(request.to_bytes(), version="1.0.4").dev_nonce
4660

For an on-air Join Accept, pass the entire ciphertext, including the encrypted
MIC. The following example uses a synthetic 16-octet block. A frame carrying
a CFList has 32 ciphertext octets.

>>> wire = bytes.fromhex("20 00112233445566778899aabbccddeeff")
>>> accept = JoinAccept.from_bytes(wire, version="1.1")
>>> JoinAccept(accept.mhdr, accept.ciphertext).to_bytes() == wire
True

Use ``JoinAcceptPayload`` with the 12 or 28 plaintext octets between MHDR and
MIC. The caller supplies plaintext separately. The ``net_id`` attribute
represents NetID in 1.0.4 and Home_NetID in 1.1. The optional ``cf_list``
holds 16 raw regional parameter octets and defaults to empty bytes.

>>> fields = JoinAcceptPayload.from_bytes(bytes.fromhex("030201 665544 efcdab89 a5 03"),
...                                       version="1.1")
>>> fields.opt_neg, fields.rx1_dr_offset, fields.rx2_data_rate
(True, 2, 5)

Bit 7 of DLSettings carries OptNeg in 1.1. For 1.0.4, supply zero in
this reserved bit and expect ``opt_neg`` to return ``None``. The codec accepts
RXDelay codes 0 through 15. See the DLSettings layouts in
`TS001-1.0.4 §6.2.6
<https://read.uberflip.com/i/1428395-ts001-1-0-4-lorawan-l2-1-0-4-specification/46>`_
and `LoRaWAN 1.1 §6.2
<https://read.uberflip.com/i/1428365-lorawan-specification-v1-1/53>`_.

Rejoin Request
--------------

Use ``RejoinRequest`` for LoRaWAN 1.1. Types 0 and 2 carry a three-octet
``net_id`` and use RJcount0. Type 1 carries an eight-octet ``join_eui`` and
uses RJcount1. In each case ``rj_count`` holds the transmitted 16-bit counter.
Supply the four MIC octets in wire order. Decoding leaves the MIC unverified.

>>> from plyrwan.frames import RejoinRequest
>>> request = RejoinRequest(mhdr=MHDR(MType.REJOIN_REQUEST, version="1.1"),
...                         rejoin_type=0, net_id=0x123456, dev_eui=0x1122334455667788,
...                         rj_count=0xabcd, mic=bytes.fromhex("aabbccdd"))
>>> request.to_bytes().hex()
'c0005634128877665544332211cdabaabbccdd'
>>> RejoinRequest.from_bytes(request.to_bytes(), version="1.1") == request
True

The complete frame is 19 octets for types 0 and 2, or 24 for type 1.
Unsupported subtypes, incorrect lengths and Rejoin in 1.0.4 raise
``ValueError``. See LoRaWAN 1.1 sections 6.2.4.1 and 6.2.4.2.

Proprietary frames
------------------

Use ``ProprietaryFrame`` in either revision to preserve every octet following
the header in ``body``, including any vendor-defined trailer. The five lower
header bits are preserved. The vendor defines the body format.

>>> from plyrwan.frames import ProprietaryFrame
>>> frame = ProprietaryFrame.from_bytes(bytes.fromhex("ff 12 34"), version="1.0.4")
>>> frame.body.hex(), ProprietaryFrame(frame.mhdr, frame.body).to_bytes().hex()
('1234', 'ff1234')

Complete frame serialization
----------------------------

Use ``plyrwan.frames.serialization`` to exchange complete frames. The readers
return a concrete frame such as ``JoinRequest`` or ``DataFrame``, selected from
the MHDR. Supply ``version`` to ``from_bytes()``, ``from_hex()`` and
``from_base64()``. The JSON reader obtains it from the document. All four
readers accept ``strict=True`` for the structural checks described below.

>>> from plyrwan.frames import serialization
>>> packet = serialization.from_bytes(bytes.fromhex("ff1234"), version="1.0.4")
>>> serialization.to_hex(packet), serialization.to_base64(packet)
('ff1234', '/xI0')
>>> serialization.from_base64('/xI0', version="1.0.4") == packet
True
>>> serialization.from_hex('FF1234', version="1.0.4") == packet
True
>>> document = serialization.to_json(packet)
>>> document
'{"lorawan_version": "1.0.4", "mtype": "PROPRIETARY", "phy_payload_hex": "ff1234"}'
>>> serialization.to_bytes(serialization.from_json(document)).hex()
'ff1234'

Export accepts concrete complete frames and ``PHYPayload`` envelopes.
Import validates the body using the selected concrete codec. Hex output uses
lowercase digits. Hex input accepts contiguous digit pairs in either case.
Base64 uses the standard alphabet with canonical padding and no whitespace.

The JSON schema is provisional before v1.0.0. Each document is an object
with exactly three required string fields. Field order is immaterial.
Missing, unknown and duplicate fields are rejected.

* ``lorawan_version`` selects ``1.0.4`` or ``1.1``.
* ``mtype`` is the case-sensitive ``MType`` enum name and must match the MHDR.
* ``phy_payload_hex`` contains the complete wire image, including the MHDR
  and any transmitted MIC or vendor trailer. This field preserves ciphertext,
  leading zeros and any reserved bits accepted during inspection.

Malformed encodings and invalid document fields raise ``InvalidFieldError``.
Incorrect Python argument types raise ``InvalidInputTypeError``. Once decoded,
wire bytes undergo the same revision and length checks as binary input.
Exports contain only transmitted bytes and protocol metadata.

Structural validation and errors
--------------------------------

Catch ``plyrwan.exceptions.ProtocolError`` to handle structural codec failures.
The following subclasses let callers distinguish the cause without parsing
the message.

* ``InvalidInputTypeError`` (also a ``TypeError``) identifies an incorrect Python
  argument type or an unreadable buffer.
* ``FrameLengthError`` (also a ``ValueError``) identifies missing, truncated or
  oversized fields, including an incorrect MIC width.
* ``InvalidFieldError`` (also a ``ValueError``) identifies out-of-range values,
  incompatible fields and reserved bits rejected by strict validation.
* ``UnsupportedProtocolError`` (also a ``ValueError``) identifies unsupported
  protocol revisions, header versions and reserved message types or subtypes.

``MHDR.from_bytes()`` defaults to strict parsing. Complete frame readers,
``PHYPayload.from_bytes()``, ``FHDR.from_bytes()`` and ``MACPayload.from_bytes()``
default to ``strict=False`` for capture inspection. Pass ``strict=True`` to
check the reserved bits in standard MHDR and downlink FCtrl fields at the
layers the selected reader decodes. For example, ``PHYPayload`` checks the
envelope, while ``DataFrame`` also checks the FHDR inside it.

>>> from plyrwan.exceptions import InvalidFieldError
>>> capture = bytes.fromhex("44 01020304 00 0000 deadbeef")
>>> try:
...     DataFrame.from_bytes(capture, version="1.1", strict=True)
... except InvalidFieldError as error:
...     print(error)
RFU must be zero in a standard MHDR
>>> DataFrame.from_bytes(capture, version="1.1", strict=False).to_bytes() == capture
True

Both modes check field boundaries and preserve proprietary header bits.
Only standalone MHDR inspection can expose a reserved message type or
unsupported standard Major. Full frame readers require a known layout.
The plaintext Join Accept payload reader always validates its field ranges
for the selected revision. Error messages identify structural problems and
omit payload and MIC contents. Authentication requires separate verification.

Cryptography
------------

The design uses established implementations of AES-128 and AES-CMAC for
payload protection and MIC generation and verification. Cryptographic handling
covers FRMPayload, Join Accept, and FOpts where the revision requires it.
The key-management scope includes AppKey, NwkKey, AppSKey, NwkSKey,
FNwkSIntKey, SNwkSIntKey, NwkSEncKey, JSEncKey, and JSIntKey, with an
interface for external secure key storage.

Activation and sessions
-----------------------

Over-the-air activation (OTAA) processes join messages and derives session
keys. Activation by personalization (ABP) starts with provisioned session
parameters. The design covers rejoin, DevEUI, JoinEUI, DevAddr, DevNonce,
and JoinNonce. Session persistence and recovery must preserve the counter
and nonce state used to detect replay across restarts.

MAC commands
------------

Each supported command will have an individual codec selected by command
identifier (CID). The command processor will enforce revision and transport
rules for FOpts and FRMPayload, queue commands, and associate requests with
answers. It will support manual and automatic processing, proprietary
extensions, and explicit handling of unknown or invalid commands.

Regional parameters
-------------------

The regional plan defines uplink and downlink channels, data rates, transmit
power, channel masks, and payload limits. Timing calculations cover time on
air and applicable duty-cycle, dwell-time, and Listen Before Talk constraints.
Custom frequency plans are intended for experiments. See :doc:`overview` for
the target RP002 regions.
