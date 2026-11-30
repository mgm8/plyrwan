#
# conf.py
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

import sphinx_rtd_theme

# Project information
project = 'PLyRWAN'
copyright = 'Copyright The PLyRWAN Contributors'
author = 'PLyRWAN Developers'
release = 'v0.0.0'

# General configuration
extensions = [
    'sphinx_rtd_theme',
]

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# Options for HTML output
html_theme = 'sphinx_rtd_theme'
html_static_path = ['img']
html_logo = "img/plyrwan.png"
html_theme_options = {
    'logo_only': True,
}

# Navigation bar title
html_title = "PLyRWAN"
html_short_title = "PLyRWAN"
