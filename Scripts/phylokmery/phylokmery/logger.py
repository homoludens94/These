#!/usr/bin/python3

import sys
import logging
import typing

def init_logger(name : str, level : str = "WARNING") -> logging.Logger:
    """
    Initializes a logging facility that displays formatted messages
    (on stdout) having level higher or equal to the given one.
    """
    _logger = logging.getLogger(name)
    for _h in _logger.handlers:
        _logger.removeHandler(_h)
        _h.flush()
        _h.close()
    _logger.setLevel(level)
    _logger_handler = logging.StreamHandler(sys.stdout)
    _logger_format = logging.Formatter('%(levelname)s:%(filename)s:%(funcName)s:%(lineno)d:%(message)s')
    _logger_handler.setFormatter(_logger_format)
    _logger.addHandler(_logger_handler)
    return _logger

if __name__ == "__main__":
    available_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
    print("-" * 80)
    for level in available_levels:
        print("Using logging level '{}'".format(level))
        _logger = init_logger(__name__, level = level)
        _logger.debug("This is a debug message.")
        _logger.info("This is a information message.")
        _logger.warning("This is a warning message.")
        _logger.error("This is a error message.")
        _logger.critical("This is a critical message.")
        print("-" * 80)
    print("That's All, Folks!!!")
