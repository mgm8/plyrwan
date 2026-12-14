Library architecture
====================

PLyRWAN exposes protocol identifiers and a structural PHYPayload codec. The diagram shows the planned
architecture for sharing one packet codec across applications, protocol
entities, and radio integrations.

.. figure:: img/architecture.png
   :alt: Applications and five protocol entities share a six-part LoRaWAN core. Radio and transport interfaces connect them to transceivers, SDRs, or a virtual radio.

   PLyRWAN components and their relationship to physical and simulated radios.

Package structure
-----------------

The Python source currently lives in ``plyrwan/`` at the repository root.
The planned layout moves it to ``src/plyrwan/`` and keeps ``tests/``,
``examples/``, and ``docs/`` at the root. The Python import name remains
``plyrwan``.

The following directories reserve space for the hardware-independent
:doc:`protocol` core. Their modules are currently placeholders.

.. list-table::
   :header-rows: 1

   * - Python namespace
     - Planned responsibility
   * - ``plyrwan.frames``
     - Parse and serialize headers, data frames, and join and rejoin messages.
       Preserve ciphertext for inspection when the caller has no keys.
   * - ``plyrwan.crypto``
     - Derive session keys, encrypt and decrypt payloads, and calculate and
       verify message integrity codes (MICs).
   * - ``plyrwan.mac``
     - Encode and decode MAC commands and maintain device and session state,
       including frame counters.
   * - ``plyrwan.activation``
     - Establish sessions through over-the-air activation (OTAA) or activation
       by personalization (ABP).
   * - ``plyrwan.regions``
     - Define channel plans, data rates, and transmission limits by region.

Public API policy
-----------------

Applications should use the import paths documented in the public API.
The current public attribute is ``plyrwan.__version__``, available after
``import plyrwan`` (see :doc:`usage`). Undocumented paths are internal and
may change as modules move. During 0.x development the public API may change
between minor releases. From 1.0 onward, breaking public API changes require
a major release.

Applications and protocol entities
----------------------------------

A packet-analysis CLI can call the core directly. An application that needs
activation, retransmission, or downlink scheduling can use the corresponding
stateful entity. The five entities in the diagram have distinct responsibilities.

End Device
   Owns activation, session counters, confirmed and unconfirmed traffic,
   acknowledgments, retransmissions, and radio timing. The plan includes RX1
   and RX2 receive windows, Class B beacons and ping slots, Class C reception,
   adaptive data rate (ADR), callbacks, and synchronous and asynchronous use.
Gateway
   Forwards packets with reception metadata, synchronizes timestamps, manages
   multiple channels, and schedules downlinks. Planned transports include the
   Semtech UDP Packet Forwarder and optional LoRa Basics Station integration.
Network Server
   Registers devices and gateways, deduplicates uplinks received by multiple
   gateways, and checks counters and MICs. It manages sessions, ADR, MAC
   commands, persistence, and downlink queues and selects a transmitting gateway.
Join Server
   Registers device identities and root keys, authenticates joins and rejoins,
   manages JoinNonce, derives session keys, and generates Join Accept messages.
   Network and application keys have separate roles. Integration targets the
   LoRaWAN Backend Interfaces.
Application Server
   Handles application messages, payload encryption and decryption, and custom
   codecs for converting binary payloads into Python structures. Planned
   interfaces include callbacks, MQTT, and REST, with optional ChirpStack
   and The Things Stack integration.

Core and adapter boundaries
---------------------------

In the planned design, dependencies point from applications and entities
toward the core. For example, a packet analyzer can pass captured bytes
directly to the frame codec. An analyzer with session keys can also call
the cryptography module to verify a MIC. Keeping these operations separate
allows structural inspection without loading a cryptographic backend.

Entities depend on the radio or transport interfaces they use. The application
supplies the concrete adapter. Adding a virtual radio or a transceiver driver
therefore requires implementing the radio interface and leaves the frame codec
independent of hardware and drivers.

A radio adapter handles transmit and receive operations and settings such as
frequency, spreading factor, bandwidth, coding rate, power, and modulation.
It returns metadata alongside the packet, including RSSI, SNR, timestamp,
frequency offset, receive frequency, and data rate. The backends in the figure
are commercial transceivers (SX126x or LR1121), software-defined radios (SDRs),
and a virtual radio. External implementations may provide modulation and
demodulation for region-appropriate LoRa, LR-FHSS, or FSK operation.

Simulation and satellite research
---------------------------------

A virtual radio and deterministic clock allow simulated devices, gateways,
and servers to repeat a join and bidirectional exchange. Planned JSON or YAML
scenarios describe synthetic traffic, packet loss, collisions, propagation
delay, clock drift, timing errors, channel conditions, and mobility. Real-time
and accelerated runs collect communication metrics.

Experimental direct-to-satellite scenarios add orbital gateways, LR-FHSS
links, Doppler, and intermittent visibility. Orbital propagation tools supply
visibility windows for scheduling and store-and-forward experiments.
Researchers can vary timing and ADR across mobile devices and multiple
orbital gateways, then compare capacity, delivery probability, and latency.
These experiments are tracked separately from standards conformance.
