#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(__file__))

import re
import shutil
import tempfile
from glob import iglob
from typing import Union, Dict, Iterator, List, Tuple, TextIO
import logger

#_logger = logger.init_logger(__name__, "DEBUG")
_logger = logger.init_logger(__name__, "INFO")

class _FileMerger:
    """
    Helper class to merge new items with potentially previsously saved
    items.
    """

    def __init__(self, filename : str, backup : str = '', tmpdir : str = '') -> None:
        """
        Builds a new _FileMerger to make easy the merge of a
        potentially existing filename.

        This object creates a temporary file to store the merging
        results.

        If an extension backup is provided and filename already
        exists, then a backup file is created which name is the
        original filename with the backup suffix.

        If the tmpdir parameter is provided, then the temporary file
        is created in that directory. Otherwise, the TMPDIR, TEMP or
        TMP environment variables are used.
        """
        _logger.debug("Creating a new _FileMerger instance for file '{}' [backup = '{}' and tmpdir = '{}']".format(filename, backup, tmpdir))
        self._filename = filename
        if os.path.exists(filename):
            if backup:
                _backup = filename + backup
                shutil.copy(filename, _backup)
                _logger.debug("Backup file '{}' created.".format(_backup))
            self._fd_in = open(filename, mode = 'r')
            _logger.debug("File '{}' opened.".format(filename))
        else:
            self._fd_in = None
            _logger.debug("No file '{}'.".format(filename))
        (_fd_out, self._tempfile) = tempfile.mkstemp(text = True, dir = tmpdir)
        self._fd_out = os.fdopen(_fd_out, "w")
        _logger.debug("Temporary file '{}' created.".format(self._tempfile))
        self._next_item = None
        self._get_next_item()

    def __del__(self) -> None:
        """
        On current _FileMerger object destruction, simply call the
        close() method.
        """
        _logger.debug("Destroying _FileMerger object associated to file '{}'.".format(self._filename))
        self.close()

    def _get_next_item(self) -> None:
        """
        Reads the next key/value pair of the file (if any).

        If their is no file (the _fd_in attribute is None), nothing
        happens.

        The file is automatically closed when its end is reached.
        """
        _logger.debug("Reading next item from file '{}' if any.".format(self._filename))
        self._next_item = None
        while self._next_item is None and self._fd_in:
            _l = self._fd_in.readline()
            if _l:
                _l = _l.strip()
                if _l:
                    _v = _l.split("\t", maxsplit = 1)
                    self._next_item = (_v[0], int(_v[1]))
            else:
                if self._fd_in is not None:
                    self._fd_in.close()
                    self._fd_in = None
        _logger.debug("Next item of file '{}' is '{}'.".format(self._filename, self._next_item))


    def merge(self, item : Tuple[str, int]) -> None:
        """
        Merge the given item (key/value) to the temporary file.

        All key lexicographically less than current key are copied as
        they are. If some key already exists with a given value, then
        the two values are added.
        """
        _logger.debug("Merge new item '{}' to data from file '{}'.".format(item, self._filename))
        _added = False
        (_k2, _v2) = item
        while not _added:
            _to_add = True
            if self._next_item:
                (_k1, _v1) = self._next_item
                if _k1 < _k2:
                    _logger.debug("Copying existing item '{}' from file '{}'.".format(self._next_item, self._filename))
                    print("{}\t{}".format(_k1, _v1), file = self._fd_out)
                    _to_add = False
                    self._get_next_item()
                else:
                    if _k1 == _k2:
                        _logger.debug("Merging item '{}' with existing item '{}' from file '{}'.".format(item, self._next_item, self._filename))
                        _v2 += _v1
                        self._get_next_item()
            if _to_add:
                _logger.debug("Writing item '{}' for future file '{}'.".format((_k2, _v2), self._filename))
                print("{}\t{}".format(_k2, _v2), file = self._fd_out)
                _added = True

    def close(self) -> None:
        """
        Copy the remaining data of the existing file if any, then
        moves the temporary file to the input filename.

        This method is automatically called on object destruction.
        """
        if self._fd_in is not None:
            _logger.debug("Copying remaining data from file '{}'.".format(self._filename))
            if self._next_item:
                _logger.debug("Copying existing item '{}' from file '{}'.".format(self._next_item, self._filename))
                (_k, _v) = self._next_item
                print("{}\t{}".format(_k, _v), file = self._fd_out)
            for _l in self._fd_in:
                _logger.debug("Copying line '{}' from file '{}'.".format(_l.strip(), self._filename))
                self._fd_out.write(_l)
            self._fd_in.close()
            self._fd_in = None
        if self._fd_out is not None:
            _logger.debug("Closing temporary file '{}'.".format(self._tempfile))
            self._fd_out.close()
            self._fd_out = None
            if os.path.exists(self._filename):
                _logger.debug("Removing existing file '{}'.".format(self._filename))
                os.unlink(self._filename)
            _logger.debug("Renaming file '{}' to '{}'.".format(self._tempfile, self._filename))
            shutil.move(self._tempfile, self._filename)

class DumpReaderWriter:

    def __init__(self, *,
                 template : str = "bsfile_%b.csv",
                 tmpdir : str = None) -> None:
        """
        Builds a DumpReaderWriter object.

        The template paramter stands for the file basename template
        which must contains the '%[0-9]+:[0-9]+b' pattern (denoted the
        wildcard).
        """
        _re = re.compile(r'%(\d+):(\d+)b')
        if not re.search(_re, template):
            _err_msg = "The template '{}' doesn't match the regular expression '{}'".format(template, _re)
            _logger.error(_err_msg)
            raise ValueError(_err_msg)
        (self._file_prefix, _prefix_length, _length, self._file_suffix) = re.split(_re, template, maxsplit = 1)
        self._prefix_length = int(_prefix_length)
        self._length = int(_length)
        self._template = template
        self._tmpdir = tmpdir or tempfile.gettempdir()
        _logger.debug("New DumpReaderWriter created:\n{}".format(self))

    @property
    def template(self) -> str:
        """Returns the file basename template of the DumpReaderWriter"""
        return self._template

    @property
    def tmpdir(self) -> str:
        """Returns the temporary directory used by the DumpReaderWriter"""
        return self._tmpdir

    @property
    def file_prefix(self) -> str:
        """
        Returns the common file prefix of all files generated by the
        DumpReaderWriter.
        """
        return self._file_prefix

    @property
    def full_file_prefix(self) -> str:
        """
        Returns the common file prefix of all files generated by the
        DumpReaderWriter, prepended by the temporary directory.
        """
        return os.path.join(self._tmpdir, self._file_prefix)

    @property
    def file_suffix(self) -> str:
        """
        Returns the common file suffix of all files generated by the
        DumpReaderWriter.
        """
        return self._file_suffix

    @property
    def prefix_length(self) -> int:
        """
        Returns the prefix length given by the wildcard of the
        DumpReaderWriter template.
        """
        return self._prefix_length

    @property
    def length(self) -> int:
        """
        Returns the length given by the wildcard of the
        DumpReaderWriter template.
        """
        return self._length

    def buildFileName(self, replacement : str, *, check : bool = True) -> str:
        """
        Constructs the file name from the template using replacement
        instead of the wildcard.

        If the check parameter is True (default), a verification is
        performed to ensure that the replacement length matches the
        template wildcard prefix length. If this check fails, then an
        exception is raised.
        """
        if check and len(replacement) != self._prefix_length:
            _err_msg = "The replacement '{}' has length {}, " \
                "which differs from the length {} " \
                "(corresponding to the template '{}')".format(replacement,
                                                              len(replacement),
                                                              self._prefix_length,
                                                              self._template)
            _logger.error(_err_msg)
            raise ValueError(_err_msg)
        return os.path.join(self._tmpdir, self._file_prefix + replacement + self._file_suffix)

    def getMatchingWildcard(self, filename : str) -> str:
        """
        Returns the part of the given filename that matches the
        wildcard of the DumpReaderWriter template.
        """
        _logger.debug("Getting wildcard part of file: '{}'.".format(filename))
        _regex = r".*{}(.*){}".format(self._file_prefix, self._file_suffix)
        _logger.debug("using regex: '{}'.".format(_regex))
        _match = re.sub(_regex, r"\1", filename)
        if not _match:
            _err_msg = "The filename '{}' doesn't match with the template '{}'.".format(filename, self._template)
            _logger.error(_err_msg)
            raise ValueError(_err_msg)
        _logger.debug("Returning '{}'.".format(_match))
        return _match

    def getMatchingFilename(self, *, check : bool = True) -> Iterator[str]:
        """
        Returns the next file from files matching the template in the
        temporary directory fo the DumpReaderWriter.

        If the check parameter is True (default), a verification is
        performed to ensure that the length of the wildcard match
        corresponds to the template wildcard prefix length. If this
        verification fails, then the matching filename is simply
        ignored.
        """
        _path_template = self.buildFileName("*", check = False)
        _logger.debug("Path template for globbing: '{}'.".format(_path_template))
        for _f in iglob(_path_template): # Sorting may require a lot of memory.
            _logger.debug("Processing file '{}'.".format(_f))
            _match = self.getMatchingWildcard(_f)
            _logger.debug("Wildcard matches '{}'.".format(_match))
            if check and len(_match) != self._prefix_length:
                _logger.debug("Length ({}) is not the expected one ({}). Skipping file...".format(len(_match), self._prefix_length))
                continue
            _logger.debug("Yielding file '{}'.".format(_f))
            yield _f

    def _get_combinations(self, comb_pref : str, fd : TextIO) -> Iterator[Tuple[str, int]]:
        """
        Iterates over each line of the given opened file (parameter
        fd) to return the pair (combinaison, count).

        Each line is assumed to be a pair string, followed by a
        tabulation then an integer. The string is appended to the
        given comb_pref in order to build the complete combination.
        """

        for _l in fd:
            _l = _l.strip()
            _logger.debug("- reading line '{}'.".format(_l))
            _val = _l.split("\t")
            _logger.debug("- line split => {}.".format(_val))
            yield (comb_pref + _val[0], int(_val[1]))

    def getCombinationsForPrefix(self, comb_prefix) -> Iterator[Tuple[str, int]]:
        """
        Iterates over the file associated to some given prefix to get
        the pairs of combinations with their associated counts.
        """
        _logger.debug("")
        _f = self.buildFileName(comb_prefix)
        _logger.debug("Processing file '{}'".format(_f))
        _logger.debug("- combinaison prefix is '{}'".format(comb_prefix))
        with open(_f, "r") as fd:
            _logger.debug("- file '{}' opened.".format(_f))
            for _c in self._get_combinations(comb_prefix, fd):
                _logger.debug("- yielding combination {}.".format(_c))
                yield _c

    def getCombinations(self) -> Iterator[Tuple[str, int]]:
        """
        Iterates over all files matching the template to get the pairs
        of combinations with their associated counts.
        """

        _logger.debug("")
        for _f in self.getMatchingFilename(check = True):
            _logger.debug("Processing file '{}'".format(_f))
            _comb_prefix = self.getMatchingWildcard(_f)
            for _c in self.getCombinationsForPrefix(_comb_prefix):
                _logger.debug("- yielding combination {}.".format(_c))
                yield _c

    def save(self, data : Dict[str, int]) -> None:
        """
        Save (and merge) the given data into the files handled by this
        DumpReaderWriter.
        """
        _logger.debug("Saving")
        (_file_merger, _last_pref) = (None, None)
        for _c in sorted(data.keys()):
            _v = data[_c]
            _logger.debug("- Saving pair {}".format((_c, _v)))
            _c_pref = _c[:self._prefix_length]
            _c_suff = _c[self._prefix_length:]
            _logger.debug("- Encoded value is now splitted in '{}' and '{}'".format(_c_pref, _c_suff))
            if _c_pref != _last_pref:
                if _file_merger is not None:
                    _file_merger.close()
                _last_pref = _c_pref
                _f = self.buildFileName(replacement = _c_pref)
                _logger.debug("- Associated file is '{}'".format(_f))
                _file_merger = _FileMerger(filename = _f, backup = '.bak', tmpdir = self._tmpdir)
            _file_merger.merge((_c_suff, _v))

    def __str__(self):
        """
        Pretty format a DumpReaderWriter object.
        """
        _s = "DumpReaderWriter:\n" \
            "- template is '{}'\n" \
            "- temporary directory is '{}'\n" \
            "- file prefix is '{}'\n" \
            "- file suffix is '{}'\n" \
            "- length of combinaison is {}\n" \
            "- length of combinaison prefix is {}\n" \
            .format(self._template,
                    self._tmpdir,
                    self._file_prefix,
                    self._file_suffix,
                    self._length,
                    self._prefix_length)
        return _s

if __name__ == "__main__":
    from time import sleep
    _logger.info("Test of the module")
    _dump_reader = DumpReaderWriter(template = "test_%3:9b.csv",
                                    tmpdir = "../examples")
    _logger.info(_dump_reader)
    for (combi, cpt) in _dump_reader.getCombinations():
        _logger.info("{} => {}".format(combi, cpt))
    _logger.info("All tests performed")
    d = { '010101011': 3, '110101011': 3, '011101011': 3, '010101010': 1,
          '010101000': 3, '110101001': 3, '011001011': 3, '010001010': 1,
          '010111111': 3, '110111111': 3, '011111111': 3, '010000000': 1 }
    _logger.info("Try to add data from {}".format(d))
    _dump_reader.save(d)
    for (combi, cpt) in _dump_reader.getCombinations():
        _logger.info("{} => {}".format(combi, cpt))

    _logger.info("Restoring example files state")
    for _code in ["010", "110", "011"]:
        _f = _dump_reader.buildFileName(_code)
        _b = _f + ".bak"
        os.unlink(_f)
        if os.path.exists(_b):
            shutil.copy(_b, _f)
            os.unlink(_b)
    print("That's All, Folks!!!")
