#!/usr/bin/env python3
import os
import sys
import argparse
import math


#generate_inclusion_graph.py best_kmers_realdata.dump_sorted_by_count_top_all > out.dot 
#ex : 
#100101
#000100
# --> combi2 ncluse dedans combi 1

class Color:
    def __init__(self, r: int, g: int, b: int):
        self.red = r
        self.green = g
        self.blue = b
    

    @property
    def red(self):
        return self._red
    
    @red.setter
    def red(self, val: int):
        if val < 0 or val > 255:
            raise Exception(f"bad color value: {val} should be in [0; 255]")
        self._red = val

    @property
    def green(self):
        return self._green
    
    @green.setter
    def green(self, val: int):
        if val < 0 or val > 255:
            raise Exception(f"bad color value: {val} should be in [0; 255]")
        self._green = val

    @property
    def blue(self):
        return self._blue
    
    @blue.setter
    def blue(self, val: int):
        if val < 0 or val > 255:
            raise Exception(f"bad color value: {val} should be in [0; 255]")
        self._blue = val

    def __str__(self):
        """
        Retourne la chaîne formattée associée au triplet rgb passé en paramètre.
        """
        return f"#{self.red:02X}{self.green:02X}{self.blue:02X}"
    
    @staticmethod
    def gradient(val : int, 
                 start = None,
                 middle = None,
                 end = None) -> "Color":
            """
            Retourne une couleur associée au pourcentage val sur la palette qui va de from à to en passant par middle.
    
            Par défaut, la couleur froide est bleue, la couleur intermédiaire est jaune et la couleur chaude est rouge.
            """
    
            if val < 50:
                s = (val / 50)
                c1 = start or Color(0, 0, 255)
                c2 = middle or Color(255, 255, 0)
            else:
                s = (val - 50) / 50
                c1 = middle or Color(255, 255, 0)
                c2 = end or Color(255, 0, 0)
            r = int(c1.red + (c2.red - c1.red) * s)
            g = int(c1.green + (c2.green - c1.green) * s)
            b = int(c1.blue + (c2.blue - c1.blue) * s)
            return Color(r, g, b)



class Node:

    _genome_list = []
    _seen_genomes = []
    _max_support = None
    _id = 0
    _root_seen = False

    @staticmethod
    def addGenome(name: str):
        Node._genome_list.append(name)
        Node._seen_genomes.append(False)
        
    @staticmethod
    def getGenome(n: int):
        return Node._genome_list[n]
        
    @staticmethod
    def unfoundNodes():
        if not Node._root_seen:
            yield Node("1" * len(Node._genome_list))
        for (g, seen) in zip(Node._genome_list, Node._seen_genomes):
            if not seen:
                yield Node(name = g)
    

    def __init__(self, combinaison: str = None, support: int = 0, /, *, name: str = None):
        Node._id += 1
        self._id = Node._id
        if combinaison:
            if len(combinaison) != len(Node._genome_list):
                raise Exception(f"The combination length ({len(combinaison)}) doesn't correspond to the number of available genomes ({len(Node._genome_list)})")
            if name:
                raise Exception("You can't give both a combination and a genome name")
            self._combinaison = combinaison
            nb = combinaison.count("1")
            if nb == 1:
                Node._seen_genomes[combinaison.find("1")] = True
            if nb == len(combinaison):
                Node._root_seen = True
        else:
            if not name:
                raise Exception("You must give either a combination or a genome name")
            pos = None
            for x in range(len(Node._genome_list)):
                if Node._genome_list[x] == name:
                    pos = x
                    break
            if pos is None:
                raise Exception(f"Genome '{name}' not found in {Node._genome_list}")
            self._combinaison = "0" * pos + "1" + ("0" * (len(Node._genome_list) - pos - 1))
            Node._seen_genomes[pos] = True
        self._support = support
        self._parents = []
        if Node._max_support is None or Node._max_support < support:
            Node._max_support = support

    @property
    def id(self):
        return self._id
    
    @property
    def combinaison(self):
        return self._combinaison
    
    @property
    def support(self):
        return self._support
    
    @property
    def parents(self):
        return self._parents
    
    @parents.setter
    def parents(self, p : "Node"):
#        print(f'DBG:check if node {p._id} is parent of {self._id}')
        if self._id == p._id:
#            print('DBG:same node, skipping')
            return
#        print('DBG:different nodes...')
        if p.includes(self) > -1: # p est dans l'ascendance
#            print(f"DBG:{self.combinaison} is included in {p.combinaison}")
            _parents = []
            _to_add = True
            for pp in self._parents:
#                print(f"DBG:Need to see if {pp.id} and {p.id} are related")
                if p.includes(pp) > -1: # p est un grand parent ou pire
#                    print(f"DBG:Yes they are, thus {p.id} is not a direct ascendant anymore")
                    _to_add = False
                    _parents.append(pp)
                elif pp.includes(p) == -1: # il faut conserver pp qui n'a pas de lien de parenté avec p
#                    print(f"DBG:No they aren't, thus {pp.id} is still a direct ascendant")
                    _parents.append(pp)
#                else:
#                    print(f"DBG:Yes they are, thus {pp.id} is not a direct ascendant anymore")
            if _to_add:
#                print(f"DBG:We need to add {p.id}")
                _parents.append(p)
            self._parents = _parents

    @property
    def genomes(self) -> list:
        """
        Retourne la liste des génomes associés aux 1 de la combinaison passée en paramètre.
        """
        return [Node._genome_list[x].strip() for x in range(len(self.combinaison)) if self.combinaison[x] == "1"]

    @property
    def toDot(self):
        gl = self.genomes
        if self.combinaison.count("1") == 1:
            shape = "rect"
            gl = gl[0]
        else:
            shape = "box3d"
        v = int(100 * math.log2(1 + self.support / Node._max_support))
        return f'{str(self)} [shape={shape}, tooltip="{gl}\nSupport: {self.support}", color="{Color.gradient(v)}"];'

    @property
    def toDotEdge(self):
        nb1 = self.combinaison.count("1")
        s = ""
        for p in self.parents:
            v = nb1 * 100 // p.combinaison.count("1")
            s += f'{self} -> {p} [color="{Color.gradient(v)}", tooltip="{v}%"];\n'
        return s
    
    def __str__(self):
        return f"N{self.id}"
    
    def includes(self, other):
        """
        fonction qui vérifie si une combinaison est inclue dans une autre combinaison en vérifiant la position des 1
    
        La fonction renvoie -1 si combine2 n'est pas inclue dans combine1 et renvoie le pourcentage du nombre de 1 de combine2 présents dans combine1 sinon.
        """
        (nb_1, nb_2) = (0, 0)
        for x in range(len(str(self._combinaison))):
            if (self.combinaison[x] == "0") and (other.combinaison[x] == "1"): #comparaison
                #print(str(combine1)[x], str(combine2)[x])
                return -1
            nb_1 += (self.combinaison[x] == "1")
            nb_2 += (other.combinaison[x] == "1")
        return (nb_2 * 100 // nb_1) #calcul du pourcentage d'inclusion (par la différence (en haut 1/6))




class Graph:
    def __init__(self, name: str):
        self._nodes = []
        self._name = name
    
    def add(self, n: Node):
        self._nodes.append(n)

    def print(self):
        print(f"digraph {self._name} {{\n########## Nodes ##########\n")
        for n1 in self._nodes:
            print(n1.toDot)
            for n2 in self._nodes:
                n1.parents = n2
        print("\n########## Edges ##########\n")
        for n in self._nodes:
            l = n.toDotEdge
            if l:
                print(l)
        print("}")
        



#Initialisation des varibles

with open(sys.argv[2], "r") as f:
    for g in f:
        g = g.strip()
        if not g:
            continue
        Node.addGenome(g)

with open(sys.argv[1], "r") as f:
    graph = Graph("G")
    for l in f:
        if not l or l.startswith("#"):
            continue
        (combine, support) = l.strip().split("\t") #recupération des comb/support
        graph.add(Node(combine, int(support)))

for n in Node.unfoundNodes():
    graph.add(n)

for n in Node.unfoundNodes():
    raise Exception(f"All genomes must have been seen!!! Thus Node {n} was created")

graph.print()



#for (g, (n, p)) in genomes_by_name.items():
#    if p is None:
#        continue
#    if n > id1:
#        (pid, v) = p
#        cpt = 100 // v
#        print(f'  {nodeId(n)} -> {nodeId(pid)} [color="{color2str(int2color(cpt))}", tooltip="{cpt}%"];')
        

