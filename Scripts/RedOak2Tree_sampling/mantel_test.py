#!/usr/bin/env python3

#This script performs a Mantel test on two input distance matrices. 
#The Mantel test is a statistical test used to determine the correlation between two distance matrices. 
#The test calculates a correlation coefficient, a p-value, and the number of observations used in the test.

#Required python packages : NumPy, scikit-bio, SciPy

#The script takes two input files as command-line arguments (tab-separated text files) containing the lower triangular distance matrix of the samples. The files should have the same number of rowsand columns.

import numpy as np
from skbio.stats.distance import mantel
import sys
from scipy.spatial.distance import squareform


# Charger les matrices triangulaires à partir de fichiers
matrix1 = np.loadtxt(sys.argv[1], delimiter="\t")
matrix2 = np.loadtxt(sys.argv[2], delimiter="\t")

# # Calculer la corrélation de Mantel
coeff, p_value, n = mantel(matrix1, matrix2)

# # Afficher la p-value
print(f"{p_value}")

