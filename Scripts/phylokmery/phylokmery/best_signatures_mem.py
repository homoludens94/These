#!/usr/bin/env python3

import os
import sys
import argparse
import logging
import datetime
import subprocess
from random import randrange
from dump import *

logging.basicConfig()
logger = logging.getLogger("Best Signature")

#Define required arguments
parser = argparse.ArgumentParser(description="Process RedOak matrix & generate the list of the best k-mer signatures", formatter_class=argparse.ArgumentDefaultsHelpFormatter)

#Main args
parser.add_argument("input_file", metavar='<input-file>', option_strings=['input-file'], type=argparse.FileType('r'),
                    help="RedOak output file ")



parser.add_argument("max", metavar='<max>', type=int,
                    help="Maximum number of binary combinations to be displayed in the list")


#Optional args

parser.add_argument("-v", "--verbosity", choices = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"], type=str, default="INFO",help="Dump filename")

OUTPUT_FORMATS = ["ASCII", "Newick"]
OUTPUT_DEFAULT_FORMAT = OUTPUT_FORMATS[0]

parser.add_argument("-f", "--format", choices = OUTPUT_FORMATS, type=str, default=OUTPUT_DEFAULT_FORMAT, help="Output format for the tree")

parser.add_argument("-d", "--dump", type=str, default=None,help="Dump filename")

parser.add_argument("-o", "--output", type=str, default=None,help="Output filename")

parser.add_argument("-s", "--size", type=int, default=10, help="Size prefix")

parser.add_argument("-n", "--size-dico", type=int, default=10000, help="Size dico")

args = parser.parse_args()

logger.setLevel(args.verbosity)

file       = args.input_file
maxx       = args.max
sizePrefix = args.size
sizeDico   = args.size_dico

dump = None
if args.dump:
    dump = open (args.dump,"w")

output = sys.stdout
if args.output:
    output = open(args.output, "w")


def cmd(cmd):
    proc = subprocess.Popen([cmd], stdout=subprocess.PIPE, shell=True)
    (out, err) = proc.communicate()
    return str(out.decode("utf-8")).split("\\n")


# 
class DicoFile:
    def __init__(self, fileName): #methode init qui prend un attr (objet courant)
        os.system("mkdir -p DicoFile")
        self._file = "DicoFile/" + str(fileName)

    def add(self, key, value): # objet courant, comb
        if os.path.exists(self._file):
            key_value = cmd('grep -w "^' + key + '" ' + self._file )[0].strip()
            if key_value == "":
                cmd('echo "' + str(key) + '\t' + str(value) + '" >> ' + self._file)
            else:
                cmd('sed -i \'s/^' + str(key_value) + '$/' + str(key) + '\t' + str(value) + '/g\' ' + self._file)
        else:
            cmd('echo "' + str(key) + '\t' + str(value) + '" >> ' + self._file)
        

    def update(self, key, value):
        key_value = cmd('grep -w "^' + key + '" ' + self._file)[0].strip()
        
        key = key_value.split("\t")[0]
        val = key_value.split("\t")[1]

        cmd('sed -i \'s/^' + str(key_value) + '$/' + str(key) + '\t' + str(value) + '/g\' ' + self._file)
        return str(key).strip() + " " + str(value).strip() 


    def get(self, key):
        return int(cmd('grep -w "^' + key + '" ' + self._file + ' | cut -f 2')[0].strip())

    def increment(self, key):
        key_value = cmd('grep -w "^' + key + '" ' + self._file)[0].strip()
        
        key = key_value.split("\t")[0]
        val = int(key_value.split("\t")[1])
        
        cmd('sed -i \'s/^' + str(key_value) + '$/' + str(key) + '\t' + str(val + 1) + '/g\' ' + self._file)
        return str(key).strip() + " " + str(val).strip() 

    def ine(self, key):
        if os.path.exists(self._file):
            key_value = cmd('grep -w "^' + key + '" ' + self._file )[0].strip()
            return key_value != ""
        else:
            return False


    def setFileName(self, fileName):
        self._file = "DicoFile/" + fileName

    @property
    def len(self):
        return int(cmd('wc -l ' + self._file + '| cut -d " " -f 1' )[0].strip())

    @property
    def file(self):
        return self._file


class IterDicoFile:
    def __init__(self): #methode init qui prend un attr (objet courant)
        self._fileNames   = os.listdir('DicoFile')
        self._currentIndiceFile = 0
        self._currentFileName = "DicoFile/" + self._fileNames[self._currentIndiceFile]
        self._currentFile = open(self._currentFileName, "r")
        self._currentLine = ""

    def next(self):
        line = self._currentFile.readline()
        
        if line == "":
            self._currentFile.close()
            self._currentIndiceFile += 1
            if self._currentIndiceFile < len(self._fileNames):
                self._currentFileName = "DicoFile/" + self._fileNames[self._currentIndiceFile]
                self._currentFile = open(self._currentFileName, "r")
                self._currentLine = self._currentFile.readline()
                return self._currentLine
            return False

        self._currentLine = line.strip()
        return self._currentLine

    @property
    def get(self):
        return self._currentFileName + str(self._currentLine)

    def close(self):
        self._file.close()

def not_in(dump_reader, key):
    for (combi, cpt) in dump_reader.getCombinations():
        if key == combi :
            return True
        #_logger.info("{} => {}".format(combi, cpt))
    return False


#Initialisation de classe 
class Partition:
    def __init__(self, mask, max_items_in_list = None): #methode init qui prend un attr (objet courant)
        self._mask = mask #prefix par self de tous les attrs
        self._liste = []
        self._dico = {}
        os.system("mkdir -p examples")
        self._dump_reader = DumpReaderWriter(template = "test_%{}:9b.csv".format(sizePrefix),
                                    tmpdir = "./examples")
        #self._dico = DicoFile("dico.tmp")
        self._compteur  = 0 #valeur maximale
        self._score_max = 0
        self._nmax = mask.count("1")
        self._max_items_in_list = max_items_in_list
        logger.debug("Partition created: {} {} {})".format(self, self._mask, self._max_items_in_list ))

    def processCombine(self, combine): # objet courant, comb
        logger.debug("Processing combination '{}'".format(combine))
        cpt = combine.count("1")
        
        prefix = combine[:sizePrefix]
        suffix = combine[sizePrefix:]
        
        logger.debug("  - it contains {} 1-bits".format(cpt))
        if cpt > 1 and cpt < self._nmax:
            logger.debug("    => This is neither a core nor a cloud k-mer for this partition (since 1 < {} < {})".format(cpt, self._nmax))
            #self._dico.setFileName(prefix)
            if combine not in self._dico and not not_in(self._dump_reader, combine):
            #if not self._dico.ine(suffix):
                logger.debug("    => First occurrence of this combination")
                if len(self._dico) >= sizeDico :
                    self._dump_reader.save(self._dico)
                    self._dico = {}
                self._dico[combine] = 1 
                #print(self._dico)
                #self._dico.add(suffix, 1)
            else:
                if combine in self._dico:
                    self._dico[combine] += 1
                    #self._dico.increment(suffix)
                else:
                    self._dump_reader.save(self._dico)
                    for (combi, cpt) in self._dump_reader.getCombinationsForPrefix(prefix):
                        if combi == combine:
                            self._dico = {combi: cpt+1}

                #logger.debug("    => This combination has been seen {} times".format(self._dico[combine]))
                #logger.debug("    => This combination has been seen {} times".format(self._dico.get(suffix)))
            if self._score_max < self._dico[combine]:
            #if self._score_max < self._dico.get(suffix):
                logger.debug("    => This is the newly most seen combination")
                self._score_max = self._dico[combine]
                #self._score_max = self._dico.get(suffix)
                self._liste = [combine]
                self._compteur = 1
            elif self._score_max == self._dico[combine]:
            #elif self._score_max == self._dico.get(suffix):
                logger.debug("    => This is another best combination")
                if self._max_items_in_list is None or self._compteur < self._max_items_in_list: #on autorise: si none on les garde tous
                    self._liste.append(combine)
                self._compteur += 1
            logger.debug("  - Now the best combinations are: {} (with a score of {})".format(self._liste, self._score_max))
        #debug
        logger.debug("End of processing")

    @property
    def numberOfCombine(self):
        return self._compteur

    @property
    def mask(self):
        return self._mask

    @property
    def numberOfKeptCombine(self):
        return self._max_items_in_list or self._compteur

    @property
    def numberOfUnkeptCombine(self):
        return max(0, self._compteur - self._max_items_in_list) if self._max_items_in_list else 0

    @property
    def liste(self):
        return self._liste

    @property
    def score_max(self):
        return self._score_max

    @property
    def dico(self):
        return self._dico

    @property
    def dump_reader(self):
        return self._dump_reader

    @property
    def nmax(self): #nombre de 1 maximum
        return self._nmax

    def dump(self, output = sys.stdout, full = False):
        print ("### Dump created at {}".format(datetime.datetime.now()), file=output)
        print ("#Command line:{}".format(" ".join(sys.argv)), file = output)
        print ("#", file = output)
        print ("#mask:{}".format(self.mask), file=output)
        print ("#number of genomes:{}".format(self.nmax), file=output)

        if full:
            print("#max_items_in_list:{} ".format(self._max_items_in_list),file=output)
            print("#number of combinations:{}".format(self.numberOfCombine),file=output)
            print("#number of kept combinations:{}".format(self.numberOfKeptCombine),file=output)
            print("#number of unkept combinations:{}".format(self.numberOfUnkeptCombine),file=output)
            print("#max occurrences of combinations:{}".format(self.score_max),file=output)
            print("#kept combinations are:",file=output)
            for l in self.liste: 
                print("# - {}".format(l),file=output)

        print("#\n#combination\tnb_occ",file=output)

        # for k,v in self.dico.items():
        #     print("{}\t{}".format(k,v),file=output)
        for (k, v) in self._dump_reader.getCombinations():
            print("{}\t{}".format(k, v),file=output)
        # itdic = IterDicoFile()
        # while itdic.next():
        #     k = itdic.get.split("\t")[0]
        #     v = itdic.get.split("\t")[1]
        #     print("{}\t{}".format(k,v),file=output)

        print("#End of file at {}".format(datetime.datetime.now()),file=output)


    def __str__(self):
        return """\
Partition:
  mask (with {} 1-bits): {}
  nb of combination (only {} are kept): {}
  list: {}
  score: {}  
""".format(self.nmax, self.mask, self.numberOfKeptCombine, self.numberOfCombine, self.liste, self.score_max)



def partition(combine, genome_list): # prend une combinaison et des genomes 
    l0, l1 = [], [] #2listes
    for (b, g) in zip(combine, genome_list):# 1er chiffre avec -> 1er genome; etc .Iteration sur la compression (combinaison) des elements des 2 listes
         if b == "0":
             l0.append(g)
         elif b == "1":
             l1.append(g)
    return (l0, l1)

def getMask(combine, filter, digit):
    c = "".join([ x if b == "1" else "-" for (x, b) in zip(combine, filter) ])
    if digit == "0":
        c = c.replace("1", "2").replace("0", "1").replace("2", "0")
    return c.replace("-", "0")

def applyMask(combine, mask):
    v = [ "1" if (b1 == "1") and (b2 == "1") else "0" for (b1, b2) in zip(combine, mask) ]
    cpt = v.count("1")
    return ("".join(v), cpt)

def classify(mask, partition):
    p = Partition(mask, partition.numberOfKeptCombine)
    if p.nmax > 2:
        # for (combine, cpt) in partition.dico.items():
        #     v, n = applyMask(combine, mask)
        #     p.processCombine(v)

        for (combine, cpt) in partition.dump_reader.getCombinations():
            v, n = applyMask(combine, mask)
            p.processCombine(v)
        # itdic = IterDicoFile()
        # while itdic.next():
        #     combine = itdic.get.split("\t")[0]
        #     cpt     = itdic.get.split("\t")[1]
        #     v, n = applyMask(combine, mask)
        #     p.processCombine(v)
        return p
    return None
    
def getGenomes(liste, mask):
    return [g for (g,i) in zip(liste, mask) if i == '1']


def recurse(p, output = sys.stdout, format = OUTPUT_DEFAULT_FORMAT, level = 0):
    if level == 0:
        if format == "ASCII":
            print("+ ({}) {}".format(len(genomes), genomes), file = output)
        elif format == "Newick":
            print("(", file = output, end='')
        else:
            logger.error("Format {} is not handled (available values are: {})".format(format, OUTPUT_FORMATS))
            quit()
        r = recurse(p, output = output, format = format, level = level + 1)
        if format == "Newick":
            print(");", file = output)
        return r

    all_solutions = (p.numberOfCombine > 1)
    indent = " " * (level * 2)
    logger.debug("{}Recursive partition of {} [level {}]".format(indent, p, level))
    if p.nmax > 2:
        nb = 0
        sep = ""
        for combine in p.liste:
            print(combine)
            nb += 1
            if nb > 1:
                continue
            for x in "01":
                logger.debug("{}- using digit {} for partitionning".format(indent, x))
                m = getMask(combine, p.mask, x)
                logger.debug("{}- The sub-mask is {}".format(indent, m))
                gl = getGenomes(genomes, m)
                logger.info("Level {} [#{}]: {}".format(level, nb, gl))
                px = classify(m, p)
                logger.debug("{}- The sub-partition is {}".format(indent, px))
                if px is None:
                    logger.info("No available partitionning => {}".format(gl))
                    if len(gl) > 0:
                        if len(gl) == 1:
                            if format == "ASCII":
                                print(indent + "---> " + gl[0], file = output)
                            elif format == "Newick":
                                print("{}{}".format(sep,gl[0]), file = output, end='')
                        elif len(gl) == 2:
                            if format == "ASCII":
                                print("{}+ (2) {}".format(indent, gl), file = output)
                                print(indent + "  ---> " + gl[0], file = output)
                                print(indent + "  ---> " + gl[1], file = output)
                            elif format == "Newick":
                                print("{}({},{})".format(sep,gl[0], gl[1]), file = output, end = '')
                        else:
                            logger.error("Unexepected situation at level {} where px is None and gl is {}".format(level, gl))
                    else:
                        logger.error("gl est vide : {}, m = {}, x = {}, level = {}".format(gl, m, x, level))
                else:
                    logger.debug("Parent partition is {}, digit is {}, sub-partition is {}".format(p, x, px))

                    if format == "ASCII":
                        print("{}+ ({}) {}".format(indent, len(gl), gl), file = output)
                    elif format == "Newick":
                        print("{}(".format(sep), file = output, end = '')

                    if px.numberOfCombine > 0:
                        if not recurse(px, output = output, format = format, level = level + 1):
                            all_solutions = False
                    else:
                        if format == "ASCII":
                            for g in gl:
                                print(indent + "  ---> " + g, file = output)
                        elif format == "Newick":
                            print(",".join(gl), file = output, end = '')

                    if format == "Newick":
                        print(")", file = output, end = '')
                sep = ","
    else:
        logger.critical("BOUHOUHOUHOUH")
        quit()
        if len(gl) > 0:
            if len(gl) == 1:
                print(indent + "===> " + gl[0], file = output)
            elif len(gl) == 2:
                print("{}+ (2) {}".format(indent, gl), file = output)
                print(indent + "  ===> " + gl[0], file = output)
                print(indent + "  ===> " + gl[1], file = output)
            else:
                logger.error("Unexpected situation at level {} where px is None and gl is {}".format(level, gl))
        else:
            logger.error("gl est vide : {}, m = {}, x = {}, level = {}".format(gl, m, x, level))
        
    logger.debug("{}End of recursion [level {}]".format(indent, level))
    return all_solutions


if __name__ == "__main__":
    genomes = []
    nb_genomes = 0
    in_header = True
    nb_line = 0
    p = None

    logger.debug("Processing File '{}'".format(file))
    for line in file:
        nb_line += 1
        line = line.strip()
        logger.debug("Processing line '{}'".format(line))
        if not line: # Si la ligne est vide, on ne fait rien
            logger.debug("=> Line is empty, skipping...")
            continue
        if ":" not in line: # La ligne en contient pas ':'
            logger.debug("=> Line has no ':'")
            if in_header:
                logger.debug("=> New genome added: '{}'".format(line))
                genomes.append(line) # On est dans l'entête
            else:
                logger.debug("=> Rainsing an exception since file is badly formatted")
                raise Exception("Line {} bad format:'{}'".format(nb_line,line)) #debug : mauvais formatage dans la ligne
        else:# il y avait :, on rentre dans la 2eme analyse
            logger.debug("=> Line contains ':'")
            if in_header:
                logger.debug("=> It is the first line after the heading section")
                nb_genomes = len(genomes) #récuperation récuperation du nbr de génomes dans la liste
                logger.debug("=> Nb of genomes: '{}'".format(nb_genomes))
                in_header=False #plus dans le header
                p = Partition("1" * nb_genomes, maxx) #2 args : mask binaire (que des 1), maxx
                logger.debug("=> Creation of Partition objet '{}'".format(p))
            l = line.split(" ") #recuper
            combine = "".join(l[2:]) # on join les champs apres les occurences 
            logger.debug("=> Processing combination '{}'".format(combine))
            p.processCombine(combine)


    logger.debug(p)
    logger.debug("Genome list: {}".format(genomes))

    if dump:
        p.dump(output = dump, full = True)
        dump.close()

    if output and args.format != "Newick":
        output.write("#Number of not listed binary combinations:" + str(p.numberOfUnkeptCombine) + "\n")
        output.write("#Max score:" + str(p.score_max) + "\n")
        output.write("##Combinations\n")

#    for combine in p.liste:
#        logger.debug("Processing combination '{}'".format(combine))
#        l0, l1 = partition(combine, genomes)
#        s = "{}:\n- {}\n- {}".format(combine, l0, l1)
#        print(s)
#        if output:
#            output.write(s + "\n")

    if recurse(p, output = output, format = args.format):
        if args.format != "Newick":
            print("# All solutions were displayed", file = output)
    else:
        if args.format != "Newick":
            print("# Not all solutions were displayed", file = output)
    if args.output:
        output.close()
