# Contributing

All contributions are welcome! If you found a bug, developed a new feature, or want to improve the documentation, there are two ways to do so: open an issue describing the suggested modification, or by opening a pull request.

Any questions or suggestions can also be addressed to Gabriel Mariano Marcelino <[contact@gabrielmm.com](mailto:contact@gabrielmm.com)>.

## Set up the development environment

From the repository root, use Python 3.14 to match GitHub Actions. Create a
virtual environment with `python -m venv .venv`. Activate it with
`source .venv/bin/activate` on Linux or macOS, or `.\.venv\Scripts\Activate.ps1`
in Windows PowerShell. Install PLyRWAN in editable mode with its test
dependencies and the tool versions used in CI.

```sh
python -m pip install -e ".[test]" ruff==0.17.6 mypy==1.18.2 pytest-cov==7.1.0
```

## Run the local checks

Run these commands from the repository root before opening a pull request.

```sh
ruff check .
ruff format --check .
python -m mypy --python-version 3.14 --check-untyped-defs plyrwan tests
python -m pytest tests/
```

If the formatting check lists files, run `ruff format .`, review the diff,
and rerun the check. To run the tests with coverage, show the lines missed
in `plyrwan`, and write the same XML report as CI, use the following command.

```sh
python -m pytest tests/ --cov=plyrwan --cov-fail-under=80 --cov-report=term-missing --cov-report=xml:coverage.xml
```

## Publish a release

Maintainers approve a new version by merging the Release Please pull request
into `main`. For GitHub and PyPI setup, tag validation, and publication checks,
see [Publish a release](docs/development.rst#publish-a-release) in the developer guide.
