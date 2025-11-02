#!/bin/bash

function generate_bitvector() {
  b=""
  nb="${1}"
  for ((i = 0; i < nb; ++i)); do
    x=$((RANDOM%2))
    b="${b}${x}"
  done
  echo "${b}"
}

function generate_file() {
  prefix="${1}"
  suffix="${2}"
  comb_prefix="${3}"
  comb_suffix="${4}"
  nb_items="${5}"
  while
    b=$(generate_bitvector "${comb_prefix}")
    fname="${prefix}${b}${suffix}"
    [ -e ${fname} ]; do
    echo "WARN:file ${fname} already exists"
  done
  echo "File ${fname} will be created"
  for ((i = 0; i < ${nb_items}; ++i)); do
    b=$(generate_bitvector ${comb_suffix})
    c=$(((RANDOM % 100) + 1))
    echo -e "${b}\t${c}"
  done | sort | uniq -w "${comb_suffix}" > "${fname}"
}

for ((i = 3; i < 6; ++i)); do
  for ((j = 0; j < 5; ++j)); do
    generate_file "test_" ".csv" ${i} $((i + 3)) 30
  done
done
