.. development.rst

   Copyright The PLyRWAN Contributors.

   PLyRWAN Documentation

   This work is licensed under the Creative Commons Attribution-ShareAlike 4.0
   International License. To view a copy of this license,
   visit http://creativecommons.org/licenses/by-sa/4.0/.

Developer guide
===============

The CI checks in ``.github/workflows/`` run on pushes to ``dev`` and on pull
requests targeting ``main`` or ``dev``. Run the checks below from the repository
root before opening a pull request. Maintainers can follow the
`Publish a release`_ section when a version is ready to ship.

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
Coverage below 80% fails the check. The terminal report lists missed lines
in ``plyrwan``. CI uploads the
generated ``coverage.xml`` as the ``coverage-report`` artifact.

.. code-block:: console

   $ python -m pytest tests/ --cov=plyrwan --cov-fail-under=80 --cov-report=term-missing --cov-report=xml:coverage.xml

Verify the codec examples and release documentation
---------------------------------------------------

Run the same offline examples as CI. With the documentation extra installed,
build the guide and treat Sphinx warnings as errors.

.. code-block:: console

   $ python examples/example_frame_codec.py
   $ python -m doctest docs/protocol.rst
   $ python -m sphinx -W -b html docs docs/_build/html

See :doc:`codec-validation` for the v0.1.0 exit criteria and test matrix.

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

Publish a release
-----------------

Merging a Release Please pull request into ``main`` approves a new PLyRWAN
release. GitHub Actions creates the tag and release notes, publishes the
Python package to PyPI, and attaches the same distributions to the GitHub
Release.

One-time setup
~~~~~~~~~~~~~~

1. Enable GitHub Actions in ``mgm8/plyrwan``. Ensure that ``release.yml`` and
   ``publish.yml`` are under ``.github/workflows/`` on ``main``, with
   ``release-please-config.json`` and ``.release-please-manifest.json`` at the
   repository root.
2. Create a fine-grained GitHub personal access token scoped to
   ``mgm8/plyrwan`` with read and write access to **Contents**, **Issues**, and
   **Pull requests**. Under **Settings → Secrets and variables → Actions**,
   save it as a repository secret named ``PLYRWAN_RELEASE_PLEASE_TOKEN``.
   Release Please uses this credential so that publishing the GitHub Release
   triggers the package workflow. Renew the secret when rotating the token.
3. Under **Settings → Environments**, configure the ``pypi`` environment.
   Under **Deployment branches and tags**, select **Selected branches and
   tags** and add a **Tag** rule matching ``v*``. Leave **Required reviewers**
   empty for automatic publication after merge, or assign reviewers to
   require a separate deployment approval.
4. On PyPI, open **Publishing** in the project settings for ``plyrwan``.
   For a first publication, use **Publishing** in your account settings to
   create a pending publisher for the project name ``plyrwan``. Select
   **GitHub Actions** and enter these values:

   =================  =================
   Field              Value
   =================  =================
   Owner              ``mgm8``
   Repository         ``plyrwan``
   Workflow filename  ``publish.yml``
   Environment        ``pypi``
   =================  =================

   The publishing job authenticates with a short-lived OIDC credential.
   See the PyPI guides for an `existing project
   <https://docs.pypi.org/trusted-publishers/adding-a-publisher/>`_ or a
   `first publication
   <https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/>`_.

Release a new version
~~~~~~~~~~~~~~~~~~~~~

1. Merge releasable changes into ``main`` with Conventional Commit messages
   such as ``fix: correct frame length validation`` or
   ``feat: add a packet decoder``. For a squash merge, check the final commit
   message. On push, **Automatic Release** opens or updates the release PR.
2. Review the proposed version in ``plyrwan/version.py`` and
   ``.release-please-manifest.json``, the entries in ``CHANGELOG.md``, and
   the CI results. Merge the release PR when ready to publish.
3. In **Actions**, follow **Automatic Release** until it publishes the
   GitHub Release, then open **Publish Python Package**. Its ``build`` job
   builds the wheel and source distribution, checks both with Twine, and
   installs each in a fresh environment. Each installation must import
   ``plyrwan`` and report the version encoded in the tag. For example,
   ``v0.1.0`` maps to ``0.1.0`` and ``v0.1.0-rc.1`` maps to ``0.1.0rc1``.
4. Confirm that the ``publish`` job succeeds and that the version and both
   files appear on the `PyPI project page <https://pypi.org/project/plyrwan/>`_.
   The ``release-assets`` job then attaches the same ``.whl`` and ``.tar.gz``
   to the corresponding `GitHub Release <https://github.com/mgm8/plyrwan/releases>`_.

Validate a tag before publication
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

To exercise the build and installation checks for an existing version tag,
run the following command from an authenticated GitHub CLI checkout.
Replace the example tag with the tag to validate.

.. code-block:: console

   $ gh workflow run publish.yml --ref v0.1.0

A manual run uploads the validated files as a workflow artifact and skips
both publishing jobs. If a real release reaches PyPI but attaching the
GitHub assets fails, choose **Re-run failed jobs** on the original workflow
run to retry the attachment using its retained artifact.
