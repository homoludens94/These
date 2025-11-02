#!/usr/bin/env python3

import Bio.Phylo as Phylo
import Bio.Phylo.TreeConstruction as PhyloTC
import os
import typing
import enum
import itertools
import logging
import re
import json
import collections
import functools
import math

try:
    import progressbar as pb
    pb.streams.wrap_stderr()
    _pb_loaded = True
except Exception as e:
    print(f"You should install the progressbar2 package in order to get a better user experience: {e}")
    _pb_loaded = False

logger = logging.getLogger(__name__)
logger.setLevel("DEBUG")
logger.setLevel("INFO")
_handler = logging.StreamHandler()
_fmt = logging.Formatter('%(levelname)s:%(module)s:%(funcName)s:%(lineno)d:%(message)s')
_handler.setFormatter(_fmt)
logger.addHandler(_handler)

logger.debug("All modules are loaded")


def _jaccard_index(union: int, intersection: int) -> float:
    if intersection > union:
        raise Exception(f"Une erreur car intersection ({intersection}) > union ({union})") 
    if union == 0:
        raise Exception(f"Une erreur car union ({union}) est vide") 
    return intersection / union

def _jaccard_distance(jaccard: float) -> float:
    return 1 - jaccard

def _mash_distance(jaccard: float, k: int) -> float:
    return -math.log(2 * jaccard / (1 + jaccard)) / k if jaccard > 0 else 1


@enum.unique
class DistanceFunction(enum.Enum):
    """
    Available distance measures
    """

    JACCARD = functools.partial(lambda union, intersection, k: _jaccard_distance(_jaccard_index(union, intersection)))

    MASH = functools.partial(lambda union, intersection, k: _mash_distance(_jaccard_index(union, intersection), k))
    
    def __call__(self, union: int, intersection: int, k : int) -> float:
        distance = self.value(union, intersection, k)
        logger.debug(f"Calling {self}({union}, {intersection}) returns {distance}")
        return distance

    def __str__(self) -> str:
        return self.name


@enum.unique
class TreeConstructionAlgorithm(enum.Enum):
    """
    Available tree construction algorithms
    """

    UPGMA = functools.partial(lambda m: PhyloTC.DistanceTreeConstructor().upgma(m))
    NJ    = functools.partial(lambda m: PhyloTC.DistanceTreeConstructor().nj(m))

    def __call__(self, matrix: PhyloTC._DistanceMatrix) -> PhyloTC.BaseTree:
        tree = self.value(matrix)
        logger.debug(f"Calling {self}(matrix) returns {tree}")
        return tree

    def __str__(self) -> str:
        return self.name


class RedOakFile2DistanceTree:
    """
    Build a distance tree from a Redoak file.
    """

    _REDOAK_FILE_REGEX_STRING = r"^([A-Z]+) \((\d+)\):(( [01])+)$"
    _REDOAK_FILE_REGEX = re.compile(_REDOAK_FILE_REGEX_STRING)

    def __init__(self,
                 /,
                 *,
                 filename: typing.Union[str, None] = None,
                 batch_size: int = 0,
                 build_matrix: bool = False,
                 distance_function: typing.Union[DistanceFunction, str] = "JACCARD",
                 build_tree: bool = False,
                 construction_algorithm: typing.Union[TreeConstructionAlgorithm, str] = "NJ",
                 show_progressbar: bool = True):
        """
        Build a RedoakFile2DistanceTree object from the given
        filename.

        Shell k-mers are processed by batch having the given size.

        If build_matrix is true, then the distance matrix is
        automatically computed, otherwise it will be computed on
        demand (see distance_matrix and distance_tree properties). It
        is possible to specify the distance function to use with the
        distance_function parameter (which is set to the "JACCARD"
        distance by default). This parameter can be set either as a
        DistanceFunction enumeration item or as a string.
        
        If build_tree is true, then the tree is automatically computed
        (it overpasses the build_matrix parameter), otherwise it will
        be computed on demand (see distance_tree property). It is
        possible to specify the trr construction algorithm to use with
        the construction_algorithm parameter (which is set to the "NJ"
        algorithm by default). This parameter can be set either as a
        TreeConstructionAlgorithm enumeration item or as a string.

        A progress bar is displayed while processing file if the
        show_progressbar is True and the library is available on the
        current python environnement.
        """
        # Private attributes to process the given file
        self._filename = filename
        self._filesize = None
        self._lineno = None
        self._current_line = None
        self._in_header = None
        self._batch_size = batch_size
        self._batch = None
        self._pbar = None
        self._show_progress = show_progressbar and _pb_loaded

        # Raw distance matrix informations
        self._genome_names = None
        self._raw_matrix = None
        self._core_kmers = None
        self._cloud_kmers = None
        self._kmers_length = None
        self._distance_matrix = None
        self._distance_tree = None

        # Distance function and tree construction algorithm to use
        self.setDistanceFunction(distance_function)
        self.setTreeConstructionAlgorithm(construction_algorithm)

        logger.debug("Object core initialisation done.")

        if build_matrix:
            logger.debug("Building matrix")
            self.buildMatrix()
        if build_tree:
            logger.debug("Building tree")
            self.buildTree()
        

    def _Error(self, message: str) -> None:
        """
        Print the given message as a formatted error then raise an
        exception.
        """
        if self._current_line is not None:
            _msg = f"{self._filename}:{self._lineno}:current processed line is '{self._current_line}'\n{message}"
        else:
            _msg = message
        logger.error(_msg, exc_info = True)
        exit(1)


    def dump(self, filename: str) -> None:
        """
        Write a JSON partial representation of current object to the
        given file (see load() method).
        """
        if os.path.exists(filename):
            self._Error(f"The file {filename} already exist and will not be overwritten.")
        data = {
            'filename': self._filename,
            'filesize': self._filesize,
            'batch size': self._batch_size,
            'genome names': self._genome_names,
            'raw matrix': self._raw_matrix,
            'core kmers': self._core_kmers,
            'cloud kmers': self._cloud_kmers,
            'kmers lenght': self._kmers_length,
            'distance function': str(self._distance_function),
            'construction algorithm': str(self._construction_algorithm)
        }
        with open(filename, 'w') as f:
            json.dump(data, f)


    def load(self, filename: str) -> None:
        """
        Read a JSON partial representation of current object from the
        given file (see dump() method).
        """
        if not os.path.exists(filename):
            self._Error(f"The file {filename} doesn't exist.")
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                logger.debug(f"Loaded data from {filename} is {data}")
                self._filename = data['filename']
                logger.debug(f"filename attribute restored to {self._filename}")
                self._filesize = int(data['filesize'])
                logger.debug(f"filesize attribute restored to {self._filesize}")
                self._batch_size = data['batch size']
                logger.debug(f"batch size attribute restored to {self._batch_size}")
                self._genome_names = data['genome names']
                logger.debug(f"genome names attribute restored to {self._genome_names}")
                self._raw_matrix = data['raw matrix']
                logger.debug(f"raw matrix attribute restored to {self._raw_matrix}")
                self._core_kmers = int(data['core kmers'])
                logger.debug(f"core kmers attribute restored to {self._core_kmers}")
                self._cloud_kmers = list(map(lambda v: int(v), data['cloud kmers']))
                logger.debug(f"cloud kmers attribute restored to {self._cloud_kmers}")
                self._kmers_length = int(data['kmers lenght'])
                logger.debug(f"kmers lenght attribute restored to {self._kmers_length}")
                self._lineno = None
                self._current_line = None
                self._in_header = None
                self._batch = None
                self._pbar = None
                self._distance_matrix = None
                self.setDistanceFunction(data['distance function'])
                logger.debug(f"distance function attribute restored to {self._distance_function}")
                self._distance_tree = None
                self.setTreeConstructionAlgorithm(data['construction algorithm'])
                logger.debug(f"tree construction algorithm attribute restored to {self._construction_algorithm}")
        except:
            self._Error(f"Something wrong occurs while trying to restore object from file {filename}")

                
            
    def setDistanceFunction(self, distance_function: typing.Union[DistanceFunction, str]) -> None:
        """
        Set the distance function and updates the distance matrix if
        it was already computed.
        """
        # Distance function to use
        if type(distance_function) is str:
            try:
                self._distance_function = DistanceFunction[distance_function]
            except:
                self._Error("May be a bug...")
        elif type(distance_function) is DistanceFunction:
            self._distance_function = distance_function
        else:
            self._Error("Type of parameter 'distance_function' ({type(distance_function)}) is not valid.")
        if self._raw_matrix:
            self._updateMatrix()
            

    def setTreeConstructionAlgorithm(self, construction_algorithm: typing.Union[TreeConstructionAlgorithm, str]) -> None:
        """
        Set the tree construction algorithm and updates the distance
        tree if a distance matrix was already computed.
        """
        if type(construction_algorithm) is str:
            try:
                self._construction_algorithm = TreeConstructionAlgorithm[construction_algorithm]
            except:
                self._Error("May be a bug...")
        elif type(construction_algorithm) is TreeConstructionAlgorithm:
            self._construction_algorithm = construction_algorithm
        else:
            self._Error("Type of parameter 'construction_algorithm' ({type(construction_algorithm)}) is not valid.")
        if self._distance_matrix:
            self._updateTree()
        

    @property
    def distance_matrix(self) -> PhyloTC._DistanceMatrix:
        """
        Return the distance matrix. If it wasn't already computed,
        then it is computed now (see buildMatrix() method).
        """
        if not self._distance_matrix:
            self.buildMatrix()
        return self._distance_matrix

    
    @property
    def distance_tree(self) -> PhyloTC.BaseTree:
        """
        Return the distance tree. If it wasn't already computed,
        then it is computed now (see buildTree() method).
        """
        if not self._distance_tree:
            self.buildTree()
        return self._distance_tree

        
    def buildMatrix(self) -> None:
        """
        Build the raw distance matrix from the current object
        associated filename.
        """
        logger.debug("Building distance matrix.")
        self._parseFile()
        self._updateMatrix()
        logger.debug("Distance matrix built.")

        
    def buildTree(self) -> None:
        """
        Build the distance tree corresponding to the current object
        associated file data.
        """
        logger.debug("Building distance tree.")
        self._updateTree()
        logger.debug("Distance tree built.")


    def _startProgressbar(self) -> None:
        """
        Initializes and starts a progress bar if the module was
        correctly loaded.
        """
        if not self._show_progress:
            return
        pbar_markers = [
            '\033[32m=\033[0m',  # Done
            '\033[33m-\033[0m',  # Batch Processing
            '\033[31m.\033[0m',  # Reading
            ' '                  # Not started
        ]
        pbar_widgets = [
            f"RF2DT {os.path.basename(self._filename)} ",
            pb.MultiRangeBar("task_values", left = '[', right = ']', markers=pbar_markers),
            " ", pb.ETA(),
        ]
        self._pbar_counts = [0, 0, 0, self._filesize]
        self._pbar = pb.ProgressBar(widgets = pbar_widgets, max_value = self._filesize)
        self._pbar.start()

        
    def _stopProgressbar(self) -> None:
        """
        Stop the progress bar some was launched.
        """
        if self._pbar:
            self._pbar.finish()
        self._pbar = None
        

    def _updateProgressbar(self, *,
                           completed: typing.Union[int, bool, None] = None,
                           processed: typing.Union[int, bool, None] = None,
                           read: typing.Union[int, bool, None] = None,
                           relative: bool = True) -> None:
        """
        Updates the progress bar some was launched.
        """
        if not self._pbar:
            return
        for i, param in enumerate([completed, processed, read]):
            if param is not None:
                if type(param) is bool:
                    self._pbar_counts[i] = self._pbar_counts[i + 1]
                else:
                    if relative:
                        self._pbar_counts[i] += param
                    else:
                        self._pbar_counts[i] = param
        values = [self._pbar_counts[i] - (self._pbar_counts[i - 1] if i > 0 else 0) for i in range(len(self._pbar_counts))]
        #logger.debug(f"The sum of progressbar values is {sum(values)} an cur val is {self._pbar_counts[2]}")
        logger.debug(f"Progressbar counts are {self._pbar_counts}")
        self._pbar.update((self._pbar_counts[1] + self._pbar_counts[2]) // 2, task_values = values)
        


    def _parseFile(self) -> None:
        """
        Parse redoak file associated to current object in order to
        compute the symmetric difference and intersection amounts of
        each pairwise genome comparisons.
        """
        try:
            self._filesize = os.path.getsize(self._filename)
        except:
            self._Error(f"The file '{self._filename}' doesn't exist or has no value.")
        self._startProgressbar()
        with open(self._filename) as f:
            self._lineno = 0
            self._genome_names = []
            self._batch = collections.Counter()
            self._in_header = True
            for l in f:
                self._updateProgressbar(read = len(l))
                self._lineno += 1
                self._current_line = l.strip()
                if self._current_line:
                    self._processLine()
        self._processBatch(force = True)
        self._stopProgressbar()

        
    def _processLine(self) -> None:
        """
        Process the (non-empty) string stored in _current_line
        attribute.
        """
        data = RedOakFile2DistanceTree._REDOAK_FILE_REGEX.match(self._current_line)
        logger.debug(f"Current line '{self._current_line}' regex processing returns '{data}'.")
        if data:
            logger.debug(f"Current line '{self._current_line}' matches the regex '{RedOakFile2DistanceTree._REDOAK_FILE_REGEX_STRING}'.")
            if self._in_header:
                logger.debug("Leaving the file header section.")
                self._in_header = False
                self._updateProgressbar(completed = True)
                logger.debug("Initialisation of core/cloud k-mers counters.")
                self._core_kmers = 0
                self._cloud_kmers = [0 for _ in range(len(self._genome_names))]
                logger.debug("Initialisation of the triangular raw.")
                self._raw_matrix = [[{ 'symmetrical difference': 0, 'intersection': 0} for j in range(i + 1)] for i in range(len(self._genome_names))]
                logger.debug(f"raw_matrix is:\n{self._raw_matrix}.")
                self._kmers_length = len(data.group(1))
            res = self._processData(kmer = data.group(1), count = int(data.group(2)), binary_string = data.group(3))
        else:
            self._genome_names.append(self._current_line)
            self._updateProgressbar(processed = True)
        logger.debug(f"End of line '{self._current_line}' processing.")

                    
    def _processData(self, *, kmer: str, count: int, binary_string: str) -> None:
        """
        Process the current data (binary_string) associated to the
        given k-mer 'kmer' which occurs in 'count' genomes.

        If the k-mer is a cloud k-mer, then its specific cloud counter
        is incremented.

        If the k-mer is a core k-mer, then the common core k-mer
        counter is incremented.

        If the k-mer is a shell k-mer (the last possible situations),
        then it is appended to the batch. The batch is processed if
        its full (according to the _batch_size attribute).
        """
        if count == 1:
            cpt = 0
            for c in binary_string:
                if c == "0":
                    cpt += 1
                elif c == "1":
                    self._cloud_kmers[cpt] += 1
                    logger.debug(f"Setting the counter of cloud k-mer of genome {cpt} (starting at index 0) to {self._cloud_kmers[cpt]}.")
                    self._updateProgressbar(processed = len(self._current_line))
                    return
                elif c == " ":
                    pass
                else:
                    self._Error(f"Badly formatted line: The character '{c}' must not appear in the binary string. Only '0', '1' separated by whitespaces are allowed.")
            self._Error(f"Badly formatted line: No occurrence of '1' was found but we expect to have exactly one '1' in the string.")
        elif count == len(self._genome_names):
            self._core_kmers += 1
            logger.debug(f"Setting the counter of core k-mer to {self._core_kmers}.")
            self._updateProgressbar(processed = len(self._current_line))
        else:
            logger.debug(f"The binary string is '{binary_string}'.")
            s = "".join(binary_string.split()) # Removing whitepaces from the binary string
            logger.debug(f"Adding string '{s}' to the current batch for being processed later.")
            self._batch[s] += 1
            self._processBatch()

    
    def _processBatch(self, /, *, force: bool = False) -> None:
        """
        Process data stored in the _batch attribute if and only if the
        batch is completelly filled (its size is greater or equal to
        the _batch_size attribute) or if the 'force' parameter is set
        to true.
        """
        if (self._batch_size and (len(self._batch) >= self._batch_size)) or force:
            elem_pbar_processed_length = (self._pbar_counts[2] - self._pbar_counts[1]) // len(self._batch) if self._pbar else 0
            for elem, cpt in self._batch.items():
                self._current_line = elem
                for i, j in itertools.combinations(range(len(self._genome_names)), 2):
                    (pi, pj) = elem[i], elem[j]
                    #logger.debug(f"Current k-mer presence info for G_{{{i}}}={pi} and for G_{{{j}}}={pj}.")
                    if pi == "0":
                        if pj == "0":
                            pass
                        elif pj == "1":
                            self._raw_matrix[j][i]['symmetrical difference'] += cpt
                            self._raw_matrix[j][j]['intersection'] += cpt
                        else:
                            self._Error(f"Badly formatted line (from batch): The character '{c}' must not appear in the binary string. Only '0', '1' are allowed.")
                    elif pi == "1":
                        self._raw_matrix[i][i]['intersection'] += cpt
                        if pj == "0":
                            self._raw_matrix[j][i]['symmetrical difference'] += cpt
                        elif pi == "1":
                            self._raw_matrix[j][i]['intersection'] += cpt
                            self._raw_matrix[j][j]['intersection'] += cpt
                        else:
                            self._Error(f"Badly formatted line (from batch): The character '{c}' must not appear in the binary string. Only '0', '1' are allowed.")
                    else:
                        self._Error(f"Badly formatted line (from batch): The character '{c}' must not appear in the binary string. Only '0', '1' are allowed.")
                self._updateProgressbar(processed = elem_pbar_processed_length)
            self._batch.clear()
            self._updateProgressbar(processed = True)
            self._updateProgressbar(completed = True)


    def _updateMatrix(self) -> None:
        """
        Turn the current _raw_matrix where each element is a pair
        storing the symmetric difference and intersection amounts
        between pairwise genomes into the distance matrix.
        """
        logger.debug("Computing distance matrix from symmetrical differences and intersections counts.")
        logger.debug(f"Raw matrix is:\n{self._raw_matrix}.")
        union = (lambda i, j: 
                 self._raw_matrix[i][j]['symmetrical difference']
                 + self._raw_matrix[i][j]['intersection']
                 + self._core_kmers
                 + self._cloud_kmers[i]
                 + self._cloud_kmers[j])
        intersection = (lambda i, j:
                        self._raw_matrix[i][j]['intersection']
                        + self._core_kmers)
        matrix = [[self._distance_function(union(i, j), intersection(i, j), self._kmers_length) for j in range(i + 1)] for i in range(len(self._genome_names))]
        logger.debug(f"Raw distance matrix is:\n{matrix}.")
        self._distance_matrix = PhyloTC.DistanceMatrix(names = self._genome_names, matrix = matrix)
        logger.debug(f"The resulting distance matrix is:\n{self._distance_matrix}")

        
    def _updateTree(self) -> None:
        """
        Compute the distance tree according to the current object
        settings.
        """
        m = self.distance_matrix
        logger.debug(f"Distance Matrix is:\n{m}")
        self._distance_tree = self._construction_algorithm(m)

            
if __name__ == '__main__':
    import sys
    import argparse

    parser = argparse.ArgumentParser(
        description = "Build a phylo-k-mer-y tree from a RedOak file.",
        epilog = "This is program is a simple [poor] prototype." 
    )

    parser.add_argument("filename", metavar="<filename>",
                        action="store", type = str, nargs='?',
                        help="The RedOak filename to process (not needed when using '--load' option).")

    parser.add_argument("--version", "-V",
                        action="version", version="%(prog)s v. 0.0",
                        help="Show the program version then exit.")

    verbosity_group = parser.add_mutually_exclusive_group()
    verbosity_group.add_argument("--verbose", "-v",
                                 action="count", default = 0,
                                 help="Increase verbosity. By default, only warning, errors and critical errors are shown). This option can be provided several time to increase verbosity.")
    verbosity_group.add_argument("--quiet", "-q",
                                 action="store_true", default = False,
                                 help="Only errors and crirical messages are shown (this overwrite the '--verbose' options, but not the '--hide-progressbar' options).")
    parser.add_argument("--hide-progressbar", dest = "show_progressbar",
                        action='store_false', default=True,
                        help="Display a progress bar while parsing input file (default)")

    dump_restore_group = parser.add_mutually_exclusive_group()
    dump_restore_group.add_argument("--dump", metavar = "<JSON file>",
                                    action='store', nargs = 1, type = str,
                                    help="Dump the raw matrix (and some other stuff) computed from the input RedOak file into the specified JSON file (see '--load' option)")
    dump_restore_group.add_argument("--load", metavar = "<JSON file>",
                                    action='store', nargs = 1, type = str,
                                    help="Restore the raw matrix (and some other stuff) from the specified JSON file (see '--dump' option)")

    parser.add_argument("--batch-size", "-b", metavar = "<size>",
                        action='store', nargs = 1, type = int, default = 0,
                        help="Set the batch size limit before processing data ('0' means 'unlimited', which is the default). The bigger the size, the faster the program will go, but the more memory it will use.")
    parser.add_argument("--distance-function", "-f", metavar = "<fct>",
                        action="extend", nargs = 1, type = str, default = None,
                        choices = DistanceFunction._member_names_,
                        help="Set the distance functions to use for building distance matrix. Available functions are:  %(choices)s. The 'JACCARD' distance is used by default. This option can be given multiple time to produce several distance matrices.")
    parser.add_argument("--tree-construction-algorithm", "-a", metavar = "<algo>",
                        action="extend", nargs = 1, type = str, default = None,
                        choices = TreeConstructionAlgorithm._member_names_,
                        help="Set the tree construction algorithm to use for building the Phylo-k-mer-y tree. Available algorithms are:  %(choices)s. The 'NJ' algorithm is used by default. This option can be given multiple time to produce several trees.")

    parser.add_argument("--ladderize-tree", "-l",
                        action="store_true", default = False,
                        help="Sort clades by ascending cardinality in the displayed tree.")

    
    args = parser.parse_args()

    if args.quiet:
        logger.setLevel("ERROR")
    else:
        if args.verbose >= 2:
            logger.setLevel("DEBUG")
        elif args.verbose == 1:
            logger.setLevel("INFO")
        else:
            logger.setLevel("WARNING")
    logger.info(f"Verbosity set to {logging.getLevelName(logger.level)}")

    rf2dt = RedOakFile2DistanceTree(filename = args.filename, batch_size = args.batch_size, show_progressbar = args.show_progressbar)

    if args.load:
        if args.filename:
            logger.warning(f"The file '{args.filename}' will be ignored since you provide the '--load' option.")
        args.load = args.load[0]
        logger.info(f"Restoring informations from file {args.load}")
        rf2dt.load(args.load)
    else:
        if not args.filename:
            parser.print_usage()
            logger.error("You must provide a valid filename or the '--load' option.")
            exit(1)
        logger.info(f"Computing k-mer repartition between pairwise genomes from file {args.filename}.")
        rf2dt.buildMatrix()
        if args.dump:
            args.dump = args.dump[0]
            logger.info(f"Dumping file {args.dump} for some future usage.")
            rf2dt.dump(args.dump)

    functions = args.distance_function if args.distance_function else ["JACCARD"]
    algos = args.tree_construction_algorithm if args.tree_construction_algorithm else ["NJ"]

    def clade_label(clade) -> str:
        return os.path.splitext(str(clade))[0] if not clade.clades else None

    for (fct, algo) in itertools.product(functions, algos):
        logger.info(f"Testing tree construction algorithm {algo} using {fct} distance.")
        rf2dt.setDistanceFunction(fct)
        rf2dt.setTreeConstructionAlgorithm(algo)

        tree = rf2dt.distance_tree

        if args.ladderize_tree:
            logger.info(f"Drawing 'sorted by clades' tree for {algo}/{fct}.")
            tree.ladderize()
        else:
            logger.info(f"Drawing tree for {algo}/{fct}.")
        Phylo.draw(tree, label_func=clade_label)
