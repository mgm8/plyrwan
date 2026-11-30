#!/usr/bin/end python

#
# setup.py
#
# Copyright The PLyRWAN Contributors.
#
# This file is part of PLyRWAN library.
#
# PLyRWAN library is free software: you can redistribute it and/or modify
# it under the terms of the GNU Lesser General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# PLyRWAN library is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Lesser General Public License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with PLyRWAN library. If not, see <http://www.gnu.org/licenses/>.
#
#

import setuptools
import os

exec(open('plyrwan/version.py').read())

with open("README.md", "r") as fh:
    long_description = fh.read()

setuptools.setup(
    name                            = "plyrwan",
    version                         = __version__,
    author                          = "Gabriel Mariano Marcelino",
    author_email                    = "contact@gabrielmm.com",
    maintainer                      = "Gabriel Mariano Marcelino",
    maintainer_email                = "contact@gabrielmm.com",
    url                             = "https://github.com/plyrwan/plyrwan",
    license                         = "LGPL-3.0-only",
    description                     = "PyModulation library",
    long_description                = long_description,
    long_description_content_type   = "text/markdown",
    platforms                       = ["Linux", "Windows", "Solaris", "Mac OS-X", "Unix"],
    classifiers                     = [
        "Development Status :: 5 - Production/Stable",
        "Environment :: Console",
        "Intended Audience :: Developers",
        "Intended Audience :: Education",
        "Intended Audience :: Science/Research",
        "Intended Audience :: Telecommunications Industry",
        "Natural Language :: English",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Topic :: Communications :: Ham Radio",
        "Topic :: Education",
        "Topic :: Scientific/Engineering",
        "Topic :: Software Development :: Libraries",
        "Topic :: Software Development :: Libraries :: Python Modules"
        ],
    download_url                    = "https://github.com/mgm8/plyrwan/releases",
    packages                        = setuptools.find_packages(),
    install_requires                = ['numpy', 'scipy'],
)
