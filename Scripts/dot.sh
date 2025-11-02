#!/usr/bin/bash
#This script creates the dot file required to build a graph (in this case combinations of distance 1)

awk -v dist="1"  '


function hamming(word, word2){
        diff = 0;
        for(i=0; i<length(word); i++){
            if( substr(word, i, 1) !=  substr(word2, i, 1) ){
                diff+=1;
            }
        }
        return diff;
    }

{
    tab[NR]=$1;
}

END{
    print "digraph D {"
    for(word=1; word<NR-1; word++){
        chain=""
        for(word2=word; word2<NR; word2++){
            if( hamming(tab[word], tab[word2]) == dist ){
                print "K"word" -> K"word2
            }
        }
    }
    print "}"

}'../Data/best_kmers_realdata.dump_sorted_by_count_top_all

