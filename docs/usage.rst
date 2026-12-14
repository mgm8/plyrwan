.. usage.rst

   Copyright The PLyRWAN Contributors.

   PLyRWAN Documentation

   This work is licensed under the Creative Commons Attribution-ShareAlike 4.0
   International License. To view a copy of this license,
   visit http://creativecommons.org/licenses/by-sa/4.0/.

Usage
=====

Check the installed package
---------------------------

After :doc:`installation`, the current public package attribute
``plyrwan.__version__`` returns the library version as a string.

.. code-block:: python

   import plyrwan

   print(plyrwan.__version__)

Planned workflows
-----------------

The examples below describe inputs and expected results for features under
development. For the available PHYPayload codec and a working example, see :doc:`protocol`.

Inspect a captured uplink
   Start with the captured PHYPayload bytes and the applicable revision.
   The decoder should identify the frame type and display field boundaries,
   the device address, and the transmitted counter field. Without session
   keys, encrypted fields remain opaque and MIC verification is unavailable.
   With the required keys and session context, the analyzer can verify
   integrity and recover the plaintext payload. Diagnostics should identify
   malformed fields and support capture import and export, including PCAP
   where applicable.
Generate a packet
   Supply a message type, fields, and revision. For a data uplink, provide
   the session context, frame counter, port, and payload. The encoder should
   validate field ranges and payload length, apply the selected cryptographic
   rules, and emit the PHYPayload bytes for a transport or a test vector.
Follow a simulated uplink
   Configure a Class A device, virtual gateway, and Network Server with a
   common regional plan. After activation, the device sends an uplink and
   opens its receive windows. The gateway forwards the bytes and reception
   metadata. The Network Server validates the frame, delivers the application
   data to the Application Server, and can schedule a downlink through the
   gateway. An SDR experiment would replace the virtual radio adapter while
   reusing the packet-processing path.
