#!/usr/bin/env python3


#This script is designed to generate a random sets of k-mer prefixes, and then search for all occurrences of those prefixes within a given dataset of k-mers stored in a file called "redoak". The number of prefix sequences generated and their length are specified as command-line arguments.


import os
import sys
import argparse
from random import *


#parse args
parser = argparse.ArgumentParser(description="Generate random prefix sets")

#MAIN ARGS
parser.add_argument("redoak", metavar="<redoak matrix file>", type=str,
                    help="redoak matrix")

#OPTION
parser.add_argument("-s", "--nb-prefix", dest='nb_prefix', type=int, default=8,
                    help="number of random prefixes")
parser.add_argument("-p", "--size-prefix", dest="size_prefix", type=int, default=5,
                    help="prefix size")

args = parser.parse_args()


#get params
#main

#options
nb_prefix   = args.nb_prefix #s
size_prefix = args.size_prefix #p


NUCL = ["A", "T", "C", "G"]# possible nucleotides


#generates a prefix of size p
def gen_prefix(p):
    prefix = ""
    for i in range(p):
        prefix += NUCL[randrange(0, len(NUCL))]

    return prefix


#generates s random prefixes of size p
def gen_sample(s, p):
    assert s <= 4**p, f"ERROR : params 's' (= {s}) need to be <= 4^p (= 4^{p} = {4**p})" #set boundarie for s

    return [gen_prefix(p) for _ in range(s)]



#get k-mer in redoak matrix
def get_kmer(s, p):
    nb = 0
    prefixs = gen_sample(s, p)
    redoak_m = open(args.redoak, "r")
    output_k = open("tmp_kmer_mat.txt", "w")

    for line in redoak_m :
        line = line.strip()
        if line[-2] in [" ", "\t"] and line[-1] in ["0", "1"]:
            if line[:p] in prefixs:
                nb += 1
                output_k.write(line + "\n")
        else:
            output_k.write(line.strip() + "\n")

    redoak_m.close()
    output_k.close()

    return nb


print(get_kmer(nb_prefix, size_prefix))







