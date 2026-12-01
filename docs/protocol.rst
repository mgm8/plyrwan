LoRaWAN core
============

The following components describe the planned core API. The selected LoRaWAN
revision determines which fields, commands, and cryptographic rules apply.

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
