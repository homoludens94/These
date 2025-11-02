#!/usr/bin/env python3

import phylokmery as pkm
import os
import shutil

if __name__ == "__main__":
    _logger = pkm.logger.init_logger("Test Phylokmery", "INFO")
    from time import sleep
    _sleep_duration = 0.15 * 0
    _dump_reader = pkm.DumpReaderWriter(template = "test_%3:9b.csv",
                                        tmpdir = "./examples")
    _logger.info(_dump_reader)
    for (combi, cpt) in _dump_reader.getCombinations():
        _logger.info("{} => {}".format(combi, cpt))
        sleep(_sleep_duration) # The timer intends to render the yielding
    _logger.info("All tests performed")
    d = { '010101011': 3, '110101011': 3, '011101011': 3, '010101010': 1,
          '010101000': 3, '110101001': 3, '011001011': 3, '010001010': 1,
          '010111111': 3, '110111111': 3, '011111111': 3, '010000000': 1 }
    _logger.info("Try to add data from {}".format(d))
    _dump_reader.save(d)
    for (combi, cpt) in _dump_reader.getCombinations():
        _logger.info("{} => {}".format(combi, cpt))
        sleep(_sleep_duration) # The timer intends to render the yielding

    _logger.info("Restoring example files state")
    for _code in ["010", "110", "011"]:
        _f = _dump_reader.buildFileName(_code)
        _b = _f + ".bak"
        os.unlink(_f)
        if os.path.exists(_b):
            shutil.copy(_b, _f)
            os.unlink(_b)
    print("That's All, Folks!!!")
