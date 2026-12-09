.. development.rst

   Copyright The PLyRWAN Contributors.

   PLyRWAN Documentation

   This work is licensed under the Creative Commons Attribution-ShareAlike 4.0
   International License. To view a copy of this license,
   visit http://creativecommons.org/licenses/by-sa/4.0/.

Developer guide
===============

The workflows in ``.github/workflows/`` run on pushes to ``dev`` and on pull
requests targeting ``main`` or ``dev``. Run the following checks from the
repository root before opening a pull request.

Set up the environment
----------------------

Use Python 3.14 to match GitHub Actions. Create a virtual environment with
``python -m venv .venv`` and activate it with ``source .venv/bin/activate``
on Linux or macOS, or ``.\.venv\Scripts\Activate.ps1`` in Windows PowerShell.
Install PLyRWAN in editable mode with its test dependencies and the tool
versions pinned in the workflows.

.. code-block:: console

   $ python -m pip install -e ".[test]" ruff==0.17.6 mypy==1.18.2 pytest-cov==7.1.0

Run unit tests and measure coverage
-----------------------------------

Run the full pytest suite in ``tests/``. During development, pass the path
of a single test module to focus on that change.

.. code-block:: console

   $ python -m pytest tests/

To reproduce the coverage workflow, run the suite with pytest-cov enabled.
The terminal report lists missed lines in ``plyrwan``. CI uploads the
generated ``coverage.xml`` as the ``coverage-report`` artifact.

.. code-block:: console

   $ python -m pytest tests/ --cov=plyrwan --cov-report=term-missing --cov-report=xml:coverage.xml

Check code style and types
--------------------------

Use Ruff to check lint rules and formatting across the repository. If the
formatting check lists files, run ``ruff format .`` and review the diff.

.. code-block:: console

   $ ruff check .
   $ ruff format --check .

Run mypy on both the library and its tests, including the bodies of
functions without type annotations.

.. code-block:: console

   $ python -m mypy --python-version 3.14 --check-untyped-defs plyrwan tests
