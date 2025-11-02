#!/usr/bin/gawk --exec
# Distance_matrix_gen.awk
# This script generates a score & distance k-mer matrix of species from Binary_matrix_gen.awk output.
# The generated distance matrix is a PHYLIP format compliant for NEIGHBOR algorithm from the Phylip package : https://evolution.gs.washington.edu/phylip/doc/neighbor.html
# Distance_matrix_gen.awk \
# Matrix_input.txt
 
BEGIN {
  cmpt_kmer = 0
  FS = "\t"
  nb = -1
}

(/^#kmer/) {
  if (nb != -1) {
    print "ERROR: number of columns already set" > "/dev/stderr"
  }
  nb = NF - 5

  for (i = 1; i <= nb; i++){
    tab_fam_col[i] = gensub(/ /, "_", "g", $(i+5))
    for (e = 1; e <= nb; e++) {
      matrice[i, e] = 0
    }
  }
  next
}

(/^[^#]/) {
  if (NF != nb + 5) {
    print "ERROR: bad number of columns" # > "/dev/stderr"
  }  
  for (i = 1; i <= nb; i++) {
    for (e = 1; e <= nb; e++) {
      if (($(i + 5) == $(e + 5)) && ($(i + 5) != 0)) {
        ++matrice[i, e]
      }
    }
  }
  ++cmpt_kmer
}

END {
  print "#matrice score" > "/dev/stderr"
  title_chain = "Family/Family";
  for (i = 1; i <= nb; i++){
    title_chain = title_chain "\t" tab_fam_col[i]
  }
  print title_chain > "/dev/stderr"

  for (i = 1; i <= nb; i++){
    chain = tab_fam_col[i]
    for (e = 1; e <= nb; e++) {
      chain = chain "\t" matrice[i, e]
    }
    print chain > "/dev/stderr"
  }
  print "\n" > "/dev/stderr"

  print "#matrice distance" > "/dev/stderr"
  print nb
  print title_chain > "/dev/stderr"
  for (i = 1; i <= nb; i++) {
    chain = tab_fam_col[i]
    for (e = 1; e <= nb; e++){
      if (e != i) {
        chain = chain "\t" (cmpt_kmer - matrice[i, e])
      } else {
        chain = chain "\t" 0
      }
    }
    print chain
  }
}
