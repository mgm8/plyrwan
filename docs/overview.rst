.. overview.rst

   Copyright The PLyRWAN Contributors.

   PLyRWAN Documentation

   This work is licensed under the Creative Commons Attribution-ShareAlike 4.0
   International License. To view a copy of this license,
   visit http://creativecommons.org/licenses/by-sa/4.0/.

Overview and roadmap
====================

The first milestone is a hardware-independent LoRaWAN codec. A packet analyst
should be able to inspect a capture using just the core. A device simulator
and a gateway should be able to reuse that code while supplying their own
clocks and transports.

Compatibility targets
---------------------

See :doc:`codec-validation` for implemented frame formats and revision coverage.
The other targets below guide future releases.

.. list-table::
   :header-rows: 1

   * - Area
     - Target
   * - Protocol revisions
     - LoRaWAN 1.0.4 and 1.1, with revision selection on object construction
       and revision-specific field validation. Earlier revisions are a
       backward-compatibility goal.
   * - Regional parameters
     - RP002 rules for EU868, EU433, US915, AU915, AS923, CN470, IN865,
       KR920, RU864, and applicable variants
   * - Entities and transports
     - Classes A, B, and C, gateways, servers, commercial radios, and SDRs
   * - Research and diagnostics
     - Simulation, experimental satellite links, and packet analysis
   * - Software and delivery
     - Linux, Windows, and macOS, typed Python interfaces, optional integrations,
       semantic versioning, and PyPI distribution

Development order
-----------------

1. Deliver standalone frame codecs, serialization, cryptography, and MICs.
2. Add activation, sessions, MAC commands, and regional parameters.
3. Implement a Class A end device and radio abstraction.
4. Implement a basic gateway, Network Server, Join Server, and Application Server.
5. Extend device support to Classes B and C, external interfaces, and simulation.
6. Add specialized SDR, LR-FHSS, and satellite capabilities.

Each phase includes documentation, tests, and validation against the applicable
LoRa Alliance revisions. The validation plan combines reference cryptographic
vectors and real frames with unit, integration, regression, property-based,
and decoder fuzz tests. Interoperability targets include commercial devices,
ChirpStack, and The Things Stack. CI, performance and coverage measurements,
and automated releases are part of the delivery plan.
