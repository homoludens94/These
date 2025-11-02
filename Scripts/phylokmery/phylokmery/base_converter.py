#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(__file__))

import base64
from typing import Type, TypeVar, Union
from enum import Enum
import logger
#_logger = logger.init_logger(__name__, "DEBUG")
_logger = logger.init_logger(__name__)

class BaseConverterEnum(str, Enum):

    """
    Enumeration of available base for representing natural integer values
    """

    BINARY = "BINARY"
    OCTAL = "OCTAL"
    DECIMAL = "DECIMAL"
    HEXADECIMAL = "HEXADECIMAL"
    BASE64URL = "BASE64URL"

"""
Module containing functions to convert string representing natural
integer values using some base to another representation in another
base.
"""

__BaseConverterEnum_T = Union[str, BaseConverterEnum]

def _get_help(coding : __BaseConverterEnum_T) -> str:
    """
    This returns the help associated to the given coding parameter.
    """
    if type(coding) != BaseConverterEnum and type(coding) != str:
        raise TypeError("The coding value must be of type 'BaseConverterEnum' or string.")
    if coding == "BINARY":
        _help = "Use the (plain) binary ASCII representation to code a value"
    elif coding == "OCTAL":
        _help = "Use the octal ASCII representation to code a value (missing leading bits are assumed to be '0')"
    elif coding == "DECIMAL":
        _help = "Use the decimal ASCII representation to code a value (missing leading bits are assumed to be '0')"
    elif coding == "HEXADECIMAL":
        _help = "Use the hexadecimal ASCII representation to code a value (missing leading bits are assumed to be '0')"
    elif coding == "BASE64URL":
        _help = "Use base 64 safe URL variant to represente to code a value (missing leading bits are assumed to be '0')"
    else:
        _choices = "\n".join(["- {}\t{}".format(c, _get_help(c)) for c in BaseConverterEnum])
        _err_msg = "Coding value '{}'. is not handled\n"\
            "Available values are:\n{}".format(coding, _choices)
        _logger.error(_err_msg)
        raise ValueError(_err_msg)
    return _help

def _get_base(coding : __BaseConverterEnum_T) -> int:
    """
    This returns the base used by the given coding parameter.
    """
    if type(coding) != BaseConverterEnum and type(coding) != str:
        raise TypeError("The coding value must be of type 'BaseConverterEnum' or string.")
    if coding == "BINARY":
        _base = 2
    elif coding == "OCTAL":
        _base = 8
    elif coding == "DECIMAL":
        _base = 10
    elif coding == "HEXADECIMAL":
        _base = 16
    elif coding == "BASE64URL":
        _base = 64
    else:
        _choices = "\n".join(["- {}\t{}".format(c, _get_help(c)) for c in BaseConverterEnum])
        _err_msg = "Coding value '{}'. is not handled\n"\
            "Available values are:\n{}".format(coding, _choices)
        _logger.error(_err_msg)
        raise ValueError(_err_msg)
    return _base

def _pad_prefix(value : str, *, padding : str = "0", multiple_of : int = 24) -> str:
    """
    Prepends the given padding string to the value in order to make
    the new value length a multiple of the modulo parameter.

    The padding string must be of length 1 otherwise an error is
    thrown.
    """
    if len(padding) != 1:
        _err_msg = "The padding parameter must be a one character string.\n"\
            "You provided '{}' of length {}.".format(padding, len(padding))
        _logger.error(_err_msg)
        raise ValueError(_err_msg)
    _n = len(value) % multiple_of
    if _n:
        value = padding * (multiple_of - _n) + value
    return value

def _neutral_digit(coding : __BaseConverterEnum_T) -> str:
    """
    Returns the neutral digit according to the coding parameter.
    """
    _digit = "0"
    if coding == "BASE64URL":
        _digit = "A"
    return _digit

def pad(value : str , length : int, coding : __BaseConverterEnum_T) -> str:
    """
    Prepends the neutral symbol to the given value in order to make
    the new value having the given length.
    """
    _n = len(value)
    _logger.debug("Value {} has length {}, will be padded at length {}".format(value, _n, length))
    if _n < length:
        _logger.debug("Need to add {} time the digit {}".format((length - _n), _neutral_digit(coding)))
        value = (_neutral_digit(coding) * (length - _n)) + value
    return value

def shorten(value : str, coding : __BaseConverterEnum_T) -> str:
    """
    Remove the uninformative prefix according to the coding parameter.
    """
    return value.lstrip(_neutral_digit(coding))

def _to_hex(value : str, coding_from : __BaseConverterEnum_T) -> str:
    """
    Returns the hexadecimal representation of the 'value' (as a
    string) encoded as specified by the parameter 'coding_from'
    """
    _base = _get_base(coding_from)
    if _base == 64:
        value = _pad_prefix(value, padding = "A")
        _logger.debug("value '{}'".format(value))
        _res = base64.urlsafe_b64decode(value).hex()
        _logger.debug("base64 value is '{}', hex is '{}'".format(value, _res))
    else:
        _res = hex(int(value, _base))[2:]
    _res = _pad_prefix(_res)
    return _res

def convert(value : str, *,
            coding_from : __BaseConverterEnum_T = "BINARY",
            coding_to : __BaseConverterEnum_T = "BINARY",
            shorten_string : bool = True) -> str:
    """
    Converts the 'value' (as a string) encoded as specified by the
    parameter 'coding_from' to its representation (still as a string)
    encoded as specified by the parameter 'coding_to'.
    """
    _logger.debug("type({}) = {}".format(value, type(value)))
    _base = _get_base(coding_to)
    _logger.debug("type({}) = {}".format(_base, type(_base)))
    _hex_value = _to_hex(value, coding_from)
    _logger.debug("type({}) = {}".format(_hex_value, type(_hex_value)))
    if _base == 64:
        _logger.debug("_hex_value = '{}'".format(_hex_value))
        _hex_value = _pad_prefix(_hex_value)
        _logger.debug("_hex_value = '{}'".format(_hex_value))
        _res = base64.urlsafe_b64encode(bytes.fromhex(_hex_value)).decode()
    elif _base == 16:
        _res = _hex_value
    elif _base == 10:
        _res = str(int(_hex_value, 16))
    elif _base == 8:
        _res = oct(int(_hex_value, 16))[2:]
    elif _base == 2:
        _res = bin(int(_hex_value, 16))[2:]
    else:
        _res = ""
    if shorten_string:
        _res = shorten(_res, coding_to)
    _logger.debug("type({}) = {}".format(_res, type(_res)))
    return _res

if __name__ == "__main__":
    _logger.info("Test of the module")
    convert("101", coding_from = "BINARY", coding_to = "DECIMAL")
    import random as rnd
    b67 = "".join([str(rnd.randint(0, 1)) for i in range(67)])
    for v in ["101010101101", "1010101", "00111", "1111000", b67]:
        for f in BaseConverterEnum:
            print("Conversion of '{}' as '{}'".format(v, f.name))
            for t in BaseConverterEnum:
                print("  - to format '{}' => ".format(t.name), end = "")
                r = convert(v, coding_from = f, coding_to = t)
                print(r)
                vv = convert(r, coding_from = t, coding_to = f)
                print("    Original value was          '{}'".format(v))
                print("    Retrieved original value is '{}'".format(vv))
                if shorten(v, f) != vv:
                    _logger.warning("original value and computed original differs")
    _logger.info("All tests performed")
    print("That's All, Folks!!!")
