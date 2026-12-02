.. installation.rst

   Copyright The PLyRWAN Contributors.

   PLyRWAN Documentation

   This work is licensed under the Creative Commons Attribution-ShareAlike 4.0
   International License. To view a copy of this license,
   visit http://creativecommons.org/licenses/by-sa/4.0/.

Installation
============

From the repository root, use Python 3.12 or later to create a virtual environment.

.. code-block:: console

   $ python -m venv .venv

Activate it with ``source .venv/bin/activate`` on Linux or macOS, or
``.venv\Scripts\Activate.ps1`` in Windows PowerShell. Install the local
package in editable mode and verify that the interpreter can import it.

.. code-block:: console

   $ python -m pip install -e .
   $ python -c "import plyrwan; print(plyrwan.__version__)"

Build this guide
----------------

Install the documentation extra from the same directory, then build the HTML.

.. code-block:: console

   $ python -m pip install -e ".[docs]"
   $ python -m sphinx -W -b html docs docs/_build/html

Open ``docs/_build/html/index.html`` in a browser. For test development, install
the ``test`` extra with ``python -m pip install -e ".[test]"`` and run
``python -m pytest`` from the repository root.
