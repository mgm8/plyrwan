#
# exceptions.py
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

"""Public exceptions for structural frame validation in PLyRWAN."""


class ProtocolError(Exception):
    """Base class for frame construction and decoding errors."""


class InvalidInputTypeError(ProtocolError, TypeError):
    """An argument has the wrong Python type or is an unusable buffer."""


class FrameLengthError(ProtocolError, ValueError):
    """A frame or field is truncated or has an invalid encoded length."""


class InvalidFieldError(ProtocolError, ValueError):
    """A field is out of range, reserved, or inconsistent with other fields."""


class UnsupportedProtocolError(ProtocolError, ValueError):
    """The selected revision, message subtype, or header version is unsupported."""
