<h1 align="center">
    <a href="https://mgm8.github.io/plyrwan/"><img src="docs/img/logo.jpg" alt="PLyRWAN" width="50%"></a>
</h1>

<a href="https://pypi.org/project/plyrwan/">
    <img src="https://img.shields.io/pypi/v/plyrwan?style=for-the-badge">
</a>
<a href="https://doi.org/10.5281/zenodo.23409360">
    <img src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.18202697-blue?style=for-the-badge">
</a>
<a href="https://pypi.org/project/plyrwan/">
    <img src="https://img.shields.io/pypi/pyversions/plyrwan?style=for-the-badge">
</a>
<a href="https://github.com/mgm8/plyrwan/blob/main/LICENSE">
    <img src="https://img.shields.io/github/license/mgm8/plyrwan?style=for-the-badge">
</a>
<a href="https://github.com/mgm8/plyrwan/actions">
    <img src="https://img.shields.io/github/actions/workflow/status/mgm8/plyrwan/test.yml?style=for-the-badge">
</a>

## Overview

PLyRWAN constructs and inspects LoRaWAN 1.0.4 and 1.1 packets without radio
hardware. It preserves ciphertext and the transmitted MIC for structural
inspection. Supply the revision when decoding bytes.

After installation, run `python examples/example_frame_codec.py` from the repository
root to construct a reference uplink and inspect its address, counter and port.
See the [codec guide](docs/protocol.rst) and [compatibility matrix](docs/codec-validation.rst).

## Dependencies

* [NumPy](https://numpy.org/)

## Installing

This library can be installed directly from the source files:

* ```python -m pip install .```

## Documentation

The documentation page is available [here](https://mgm8.github.io/plyrwan/). Instructions to build the documentation page are described below.

Contributing instructions are also available [here](https://github.com/mgm8/plyrwan/blob/main/CONTRIBUTING.md).

### Dependencies

* [Sphinx](https://pypi.org/project/Sphinx/)

### Building the Documentation

The documentation pages can be built with Sphinx by running the following command inside the ``docs`` folder:

* ```make html```

## Citing

If you use PLyRWAN in your academic work or project, you can cite it:

```
@misc{marcelino2026,
    author       = {Marcelino, Gabriel Mariano},
    title        = {PLyRWAN},
    month        = dez,
    year         = 2026,
    howpublished = {Zenodo},
    doi          = {},
    url          = {},
}
```

## License

This project is licensed under LGPLv3 license.
