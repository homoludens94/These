#!/usr/bin/gawk --exec

#Script de formatage pour l'afc 


BEGIN{
  print "FormalContext Rice"
  print "algo ares"
}
{if(substr($0, 1, 1)=="#"){chain=""; if(substr($0, 1, 5)=="#kmer"){n=split($0, sp, "\t"); chain="||"; 
  for(i=6; i<=n; i++){chain=chain""sp[i]"|"}; print chain}}

else{n=split($0, sp, "\\s"); 
    split(sp[2], sp2, "\s"); chain="|"sp[1]"|"; for(i=6; i<=n; i++){if(sp[i]=="1"){chain=chain"x|"}

else{chain=chain"|"}}; print chain;}}
