#!/bin/bash                                                                                                                                                                                                                                                                    
#
# == Set SGE options:
#
# -- ensure BASH is used
# -- run the job in the current working directory (where qsub is called)
#$ -cwd
# -- specify an email address
#$ -M nastasija.mijovic@lirmm.fr
# -- specify when to send the email when job is (a)borted,
# -- (b)egins or (e)nds
#$ -m abes
# -- Use the following, so you can catch the errors thrown by SGE if your job fails
# -- to submit.
#$ -w e
####
# -- request 40 slots on 1 node, it will get 5GB memory per slot for a total of 200GB
# -- for the entire job.  -pe is the flag for parallel environment, pe_slots is the basic
# -- parallel environment on Cluster. Pour chaque noeud on fait tourner 40 jobs (parallel_40) pour un total de 40 jobs donc 1 noeud avec 40 jobs par noeuds
#$ -pe mpi 10
# -- request 5GB of memory per slot (jobs), for a total of 40*5= 200GB
#$ -l h_vmem=5G
# -- Use long.q
#$ -q all.q
# -- Verbose and output name
#$ -V -N RedOak
# -- output in work
#$ -o $HOME/$JOB_NAME-$JOB_ID.out
# -- output in work
#$ -e $HOME/$JOB_NAME-$JOB_ID.err

# == Your job info goes here
export OMP_STACKSIZE=128M
export PATH=/usr/lib64/openmpi/bin:$PATH
export LD_LIBRARY_PATH=/usr/lib64/openmpi/lib:$LD_LIBRARY_PATH
export MPI_BIN=/usr/lib64/openmpi/bin
export MPI_SYSCONFIG=/etc/openmpi-x86_64
export MPI_INCLUDE=/usr/include/openmpi-x86_64
export MPI_LIB=/usr/lib64/openmpi/lib
export MPI_COMPILER=openmpi-x86_64
export MPI_SUFFIX=_openmpi
export MPI_HOME=/usr/lib64/openmpi

if test -z "${SGE_O_WORKDIR}"; then
  exec qsub "$0"
fi

/usr/lib64/openmpi/bin/mpirun \
  -np 10 \
  --map-by ppr:5:node \
  /auto/mancheron/local_install/bin/redoak \
  --genome /beegfs/home/nmijovic/67fasta \
  --config /beegfs/home/nmijovic/67fasta.yaml \
  --kmer 30 \
  --prefix-size 10 \
  --output redoak_matrix_67g \


