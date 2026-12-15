Frame compatibility and verification
====================================

The v0.1.0 codec builds and inspects complete wire frames without hardware.
Select the L2 revision explicitly. The matrix covers structural validation;
cryptography, replay protection, regional payload limits and radio
interoperability belong to later milestones.

Requirement-to-test matrix
--------------------------

“Both” means LoRaWAN 1.0.4 and 1.1. Section numbers refer to the
`LoRaWAN 1.0.4 specification <https://read.uberflip.com/i/1428395>`_
and the `LoRaWAN 1.1 specification
<https://lora-alliance.org/wp-content/uploads/2020/11/lorawantm_specification_-v1.1.pdf>`_.
Test names below are pytest node IDs relative to ``tests/``. Run one directly,
for example ``python -m pytest tests/test_data_frame.py::test_complete_frame_vectors``.

.. list-table::
   :header-rows: 1
   :widths: 23 19 58

   * - Requirement and API
     - Revision and layout
     - Evidence and fixture source
   * - Resolve MType and preserve header bits with ``MHDR``
     - Both, §4.2
     - ``test_header.py::test_message_type_vectors`` uses fixed octets.
       ``test_header.py::test_inspect_every_octet`` exercises all 256 values.
   * - Locate body and visible MIC with ``PHYPayload``
     - Both, §4.1
     - ``test_phy.py::test_published_uplink`` checks the lora-packet uplink.
       ``test_phy.py::test_frame_envelopes`` checks synthetic envelope boundaries.
   * - Build and inspect confirmed and unconfirmed uplinks and downlinks with ``DataFrame``
     - Both, §§4.2.1, 4.3
     - ``test_data_frame.py::test_complete_frame_vectors`` checks the published
       uplink and three hand-encoded frames against independently specified fields.
   * - Bound FOpts, FPort and FCnt with ``FHDR`` and ``MACPayload``
     - Both, §§4.3.1–4.3.2
     - ``test_data.py::test_optional_port`` covers port presence.
       ``test_data_frame.py::test_maximum_options_at_mic_boundary`` checks a
       hand-encoded maximum-length FOpts field and its truncated variant.
   * - Encode and inspect ``JoinRequest``
     - 1.0.4 §6.2.5; 1.1 §6.2.2
     - ``test_join.py::test_request_vector`` uses a hand-encoded pair of EUIs
       and DevNonce with distinct octets to expose byte-order errors.
   * - Preserve encrypted ``JoinAccept`` and parse ``JoinAcceptPayload`` separately
     - 1.0.4 §6.2.6; 1.1 §6.2.3
     - ``test_join.py::test_published_join_accept`` checks a brocaar/lorawan wire
       vector. ``test_encrypted_accept`` and ``test_plaintext_vector`` in the same
       module cover both ciphertext lengths, OptNeg and optional CFList.
   * - Select the subtype-specific identifier and counter with ``RejoinRequest``
     - 1.1 §§6.2.4.1–6.2.4.2
     - ``test_rejoin.py::test_wire_vectors`` uses hand-encoded type 0 and
       brocaar/lorawan vectors for types 1 and 2. ``test_rejoin.py::test_revision``
       verifies rejection under 1.0.4.
   * - Preserve vendor header bits and body with ``ProprietaryFrame``
     - Both, §4.2.1
     - ``test_proprietary.py::test_proprietary_frame`` uses synthetic headers and
       empty, short and longer bodies with vendor-defined trailing bytes.
   * - Report structural errors and support strict and inspection modes
     - Both, PLyRWAN API
     - ``test_validation.py::test_capture_modes`` compares both modes on the same
       synthetic frames. ``test_validation.py::test_truncated_prefixes`` checks
       incomplete frames and ``test_validation.py::test_safe_errors`` checks messages.
   * - Convert frames using ``serialization``
     - Both, PLyRWAN API
     - ``test_serialization.py::test_frame_representations`` checks bytes, hex,
       independently encoded OpenSSL Base64 and JSON against codec fixtures.
       ``test_serialization.py::test_invalid_json`` covers malformed metadata.

Published fixture sources are the `lora-packet README
<https://github.com/anthonykirby/lora-packet#readme>`_ and the
`brocaar/lorawan PHYPayload tests
<https://github.com/brocaar/lorawan/blob/master/phypayload_test.go>`_.
Synthetic vectors use explicit field values and expected octets. MICs are
compared as transmitted bytes. See :doc:`protocol` for executable API examples.

v0.1.0 exit criteria
--------------------

For the release candidate, verify each row against its tests, run the uplink
example and protocol doctests, and build the documentation. The full suite
must pass with at least 80% line coverage of ``plyrwan``. Review the coverage
report alongside the wire vectors to assess critical paths. Confirm all
applicable pull-request CI jobs pass on the candidate commit. The
:doc:`development` guide gives the commands and coverage artifact name.
