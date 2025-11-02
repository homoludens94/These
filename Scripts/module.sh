#!/bin/bash

#Unload/load des modules car conflit sur le cluster pour le compiler gcc chargé

module unload compiler/gcc/6.3.0
module load bioinfo/R/4.0.3


Rscript UpsetR.R #Appell du script R pour générer les plots
