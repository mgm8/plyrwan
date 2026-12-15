.. usage.rst

   Copyright The PLyRWAN Contributors.

   PLyRWAN Documentation

   This work is licensed under the Creative Commons Attribution-ShareAlike 4.0
   International License. To view a copy of this license,
   visit http://creativecommons.org/licenses/by-sa/4.0/.

Usage
=====

Build and inspect an uplink
---------------------------

After :doc:`installation`, run this example from the repository root.
It constructs an unconfirmed uplink using the ciphertext and MIC from the
published lora-packet example, checks the transmitted bytes, then reads
the address, counter and port. Supply the revision from the device context.
The structural codec preserves the supplied MIC without verifying it.

.. code-block:: console

   $ python examples/example_frame_codec.py
   40f17dbe4900020001954378762b11ff0d
   DevAddr=0x49be7df1 FCnt=2 FPort=1

.. literalinclude:: ../examples/example_frame_codec.py
   :language: python
   :start-at: from plyrwan.frames

See :doc:`protocol` for join messages, data in either direction, proprietary
frames, serialization and error handling. See :doc:`overview` for planned
device, network and radio integrations.
