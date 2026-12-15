# PLyRWAN examples

The `examples/` directory contains short Python scripts that show how to use the public PLyRWAN API.

## Check the package version

From the repository root, install PLyRWAN in an active Python virtual environment:

```sh
python -m pip install -e .
```

Run this command to check that Python can import the package and print its version:

```sh
python -c "import plyrwan; print(plyrwan.__version__)"
```

For help creating and activating the environment, see the [installation guide](../docs/installation.rst).

## Construct and inspect an uplink

Run `python examples/example_frame_codec.py` after installing the package. The script
compares its output with the published lora-packet uplink, then prints the
wire bytes, DevAddr, FCnt and FPort. It runs locally without keys or hardware.
