#!/bin/bash

# This script takes an input matrix of Jaccard distances between
# genomes, and it calculates the mean p-value and the mean number of
# k-mers for different combinations of prefix sizes and numbers of
# prefixes using the Mantel test.

# commandline params : ./mean_prefix_info.sh <bootstrap-nb> <p> <s> <redok_kmer-file>

# bootstrap-nb : integer representing the number of iterations to run
# p : int representing the max prefix size
# s : number of prefixes
# redok_kmer-file: path to redoak matrix containing Jaccard distance

# Example : ./mean_prefix_info.sh 10 4 2 Redoak_index_citrus_sample

# REQUIRE : redoak2treeMatrix.py, prefix_generator.py, mantel_test.py and the test file in the same directory
# Libraries : NumPy, scikit-bio, SciPy


# Paramaters initialisation

set -e # Abort on error

PROGNAME="$(basename "$0")"
PROGDIR="$(dirname "$0")"

if [ ${#@} -ne 4 ]; then
  echo "usage: ${PROGNAME} <bootstrap-nb> <p> <s> <redok_kmer-file>"
  false
fi

NB_TURN=${1};
MAX_NB_PREFIX=${2};
MAX_NB_SIZE_PREFIX=${3};
MAT_REDOAK=${4};
REDOAK2TREEMATRIX_PATH="${PROGDIR}/../RedOak2Tree/redoak2treeMatrix.py --hide-progressbar"
PREFIX_GENERATOR_PATH="${PROGDIR}/prefix_generator.py"
MANTEL_TEST_PATH="${PROGDIR}/mantel_test.py"


# Function that convert the given input file which is assumed to describe a lower triangular matrix
# to an output file which contains the symmetric matrix (format required by the python mantel package)
function lowerTriangularMatrix2symmetricMatrix() {
  local input_file="${1}"
  local output_file="${2}"

  echo -en "Conversion of triangular matrix from '${input_file}'...\t"
  awk '
    BEGIN {
      FS = "\t" # Input field separator
      nb = 0
    }
    {
      if ((NF != (nb + 3)) || ($NF != "")) {
        # Each line is assumed to have a genome name in first column, at least one more value than the preceeding line and a trailing tabulation.
        print "Error while reading file \"" FILENAME "\" (line " NR ")." > "/dev/stderr"
        print "Expect " (nb + 3) " columns but found " NF "." > "/dev/stderr"
        print > "/dev/stderr"
        exit 1
      }
      for (i = 1; i < NF; i++) {
        mat[NR, i] = $(i + 1)
        if (i < NR) {
          mat[i, NR] = $(i + 1)
        }
      }
      nb = NF - 2
    }
    END {
      ORS="\t"; # Output record separator
      for(row=1; row<=nb; row++){
        for(col=1; col<=nb; col++){
          print mat[row,col]
        }
        printf "\n"
      }
    }' "${input_file}" \
  | sed 's,\t$,,' \
  > "${output_file}"
  echo "=> Symmetric matrix created in '${output_file}'"
}


echo "Building a symetric distance matrix for all..."
${REDOAK2TREEMATRIX_PATH} -f JACCARD "${MAT_REDOAK}"; #sometimes python3.10 is required to run the script

mv out.txt matrix_Redoak.txt

lowerTriangularMatrix2symmetricMatrix matrix_Redoak.txt m1_sym.txt

echo "Computing mean values"
echo -e "#s\tp\tp_value_mean\tp_value_var\tnb_kmer_mean\tnb_kmer_var" > prefix_results.csv;
for ((prefix_size = 1; prefix_size <= ${MAX_NB_SIZE_PREFIX}; prefix_size *= 2))
do
  echo "* generation of samples from '${MAT_REDOAK}' using k-mer prefixes of length ${prefix_size}"
  # For each combination of prefix size and number of prefixes, the
  # script runs NB_TURN turns, and for each turn, it calculates the
  # number of k-mers for the given prefix size and number of prefixes
  # using another script called prefix_generator.py
  for ((nb_prefix = 1; nb_prefix <= ${MAX_NB_PREFIX}; nb_prefix *= 2));
  do
    if [ ${nb_prefix} -gt $((4**prefix_size)) ]; then
      continue
    fi
    echo "  + filtering using ${nb_prefix} k-mer prefixe(s)"
    touch info.txt;
    for turn in $(seq 1 ${NB_TURN});
    do
      p_value=
      nb_kmer=
      #-p size prefix -s nb prefix
      #computes the number of k-mers and generates a temporary file named "tmp_kmer_mat.txt" containing the matrix associated with the identified k-mers
      echo "    Trial ${turn}/${NB_TURN}:"
      nb_kmer=`${PREFIX_GENERATOR_PATH} "${MAT_REDOAK}" -p ${prefix_size} -s ${nb_prefix}`
      ##ouput : tmp_kmer_mat.txt

      if [ ${nb_kmer} -gt 0 ]; then

        #computes the distance matrix
        echo "    - Computation of the pairwise genome Jaccard distances from this sample"
        ${REDOAK2TREEMATRIX_PATH} -f JACCARD "tmp_kmer_mat.txt";
        ##output : out.txt
        rm -f tmp_kmer_mat.txt

        #conversion to symmetric matrix
        echo -en "    - "
        lowerTriangularMatrix2symmetricMatrix out.txt m2_sym.txt
        rm -f out.txt

        #computing the p-value
        echo "    - Computation of the Mantel test between the this distance matrix and the 'real' distance matrix."
        p_value=`${MANTEL_TEST_PATH} m1_sym.txt m2_sym.txt`
        rm -f m2_sym.txt
      else
        echo "    - Empty generated sample. Ignored"
        rm -f tmp_kmer_mat.txt
        continue
        p_value="-"
      fi

      echo -e "${p_value}\t${nb_kmer}" >> info.txt
    done

    #calculates the mean p-value and the mean number of k-mers over all turns for the given prefix size and number of prefixes
    awk '
      BEGIN {
        sp=sk=sp2=sk2=0
      }
      {
        sp += $1;
        sp2 += $1 * $1;
        sk += $2;
        sk2 += $2 * $2;
      }
      END {
        if (NR) {
          OFS="\t"
          sp /= NR
          sp2 /= NR
          sp2 -= sp * sp
          sk /= NR
          sk2 /= NR
          sk2 -= sk * sk
          print sp,sp2,sk,sk2
        }
      }' info.txt \
      > mean.txt
    cat mean.txt
    rm -f info.txt

    #Get result
    sed "s,^,${prefix_size}\t${nb_prefix}\t," mean.txt >> prefix_results.csv
    rm -f mean.txt
  done;

done;

rm -f m1_sym.txt
rm -f matrix_Redoak.txt
echo "That's All, Folks!!!"

