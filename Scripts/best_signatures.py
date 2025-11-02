#!/bin/usr/env python3

import os
import sys
import argparse


#lancer le script : best_signatures.py -o res ../Data/sample_genomes2 5

#Define required arguments
parser = argparse.ArgumentParser(description="Process RedOak matrix & generate the list of the best k-mer signatures", formatter_class=argparse.ArgumentDefaultsHelpFormatter)

#Main args
parser.add_argument("input_file", metavar='<input-file>', option_strings=['input-file'], type=argparse.FileType('r'),
                    help="RedOak output file ")

parser.add_argument("max", metavar='<max>', type=int,
                    help="Maximum number of binary combinations to be displayed in the list")


#Optional args
parser.add_argument("-o", "--output", type=str, default=None,help="Output filename")
args = parser.parse_args()


file      = args.input_file
maxx      = args.max
output_name    = args.output
output = None
if output_name:
    output = open(output_name, "w")


#Initialisation
class Partition:
    def __init__(self, mask, max_items_in_list = None):
        self._mask = mask
        self._liste = []
        self._dico = {}
        self._compteur  = 0
        self._score_max = 0
        self._nmax = mask.count("1")
        self._max_items_in_list = max_items_in_list

    def processCombine(self, combine):
        cpt = combine.count("1")
        if cpt > 1 and cpt < self._nmax:
            if combine not in self._dico:
                self._dico[combine] = 1
            else:
                self._dico[combine] += 1
            if self._score_max < self._dico[combine]:
                self._score_max = self._dico[combine]
                self._liste = [combine]
                self._compteur = 1
            elif self._score_max == self._dico[combine]:
                if self._max_items_in_list is None or self._compteur < self._max_items_in_list:
                    self._liste.append(combine)
                self._compteur += 1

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
    def nmax(self):
        return self._nmax

    


def partition(self, combine, genome_list):
    l0, l1 = [], []
    for (b, g) in zip(combine, genome_list):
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
        for (combine, cpt) in partition.dico.items():
            v, n = applyMask(combine, mask)
            p.processCombine(v)
        return p
    return None
    
def getGenomes(liste, mask):
    return [ g if i == '1' for (g,i) in zip(liste, mask)]

genomes = []
nb_genomes = 0
in_header=True
nb_line=0
p = None

for line in file:
    nb_line += 1
    line = line.strip()
    if not line:
        continue
    if ":" not in line:
        if in_header:
            genomes.append(line)
        else:
            raise Exception("Line {} bad format:'{}'".format(nb_line,line))
    else:
        if in_header:
            nb_genomes = len(genomes)
            in_header=False
            p = Partition("1" * nb_genomes, maxx)
        l = line.split(" ")
        combine = "".join(l[2:])
        p.processCombine(combine)


print("Number of not listed binary combinations:", p.numberOfUnkeptCombine)
print("Max score:", p.score_max)
print("##Combinations")
if output:
    output.write("#Number of not listed binary combinations:" + str(p.numberOfUnkeptCombine) + "\n")
    output.write("#Max score:" + str(p.score_max) + "\n")
    output.write("##Combinations\n")


for combine in p.liste:
    l0, l1 = partition(combine, genomes)
    s = "{}:\n- {}\n- {}".format(combine, l0, l1)
    print(s)
    if output:
        output.write(s + "\n")

def recurse(p, level = 0):
    if p.nmax > 2:
        nb = 0
        for combine in p.liste:
            nb += 1
            for x in "01":
                m = getMask(combine, x)
                print("Level {} [#{}]: {}".format(level, nb, getGenomes(genomes, m))
                px = classify(m, p)
                recurse(px, level + 1)
