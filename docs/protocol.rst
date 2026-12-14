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

Frames
------

The codec will identify Join Request, Join Accept, Rejoin Request, confirmed
and unconfirmed data in either direction, and Proprietary messages. It will
serialize message objects to bytes and parse received bytes with length and
field validation. For a data frame, the inspection path runs from PHYPayload
through MHDR and MACPayload to FHDR (DevAddr, FCtrl, FCnt, FOpts), optional
FPort and FRMPayload, and the trailing message integrity code (MIC).
Binary, hexadecimal, Base64, and JSON representations serve capture, exchange,
and inspection workflows.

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
