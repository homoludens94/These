######################################################################################
rm(list=ls())
######################################################################################
#written by N
#Date : March 09
################################ INTIALISATION #######################################

# Vérifie si que les package sont installés, les installe si nécessaire, puis les initialise
#for (i in c("tidyverse", "GenomicFeatures", "GenomicRanges", "rtracklayer", "Biostrings", "BSgenome")) {
 # require(i, character.only = T) || install.packages(i, repos = "http://cloud.r-project.org")
#  library(i, character.only = T) } 

install.packages("UpSetR", repos = "http://cran.us.r-project.org")
library(UpSetR)


## Pour juste initialiser les packages :
#sapply(c("tidyverse", "GenomicFeatures", "GenomicRanges", "rtracklayer"), require, character.only = T)

####################################### START #######################################


genomes <- read.csv("~/Excalibur/real_data/UpsetR_Binary_Matrix_80", sep="\t")
##png("UpsetR_histogram_50.png")
#Empty intersections:
#upset(genomes, empty.intersections = "on", order.by = "freq")

upset(genomes, order.by = "freq")

#Group by sets: 
#upset(genomes, nintersects = 70, group.by = "sets", cutoff = 7)
##dev.off()
