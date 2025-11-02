#!/usr/bin/gawk --exec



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
	for(word=1; word<=NR; word++){
		chain=""
		#for(word2=1; word2<NR; word2++){ #decomenter pour afficher la  matrice totale et commenter celle du bas
		for(word2=word; word2<NR; word2++){
			chain=chain""hamming(tab[word], tab[word2])" "
		}
		print chain
	}
}



BEGIN { #message de début
   print "Processing k-mer combinations ..." > "/dev/stderr"
  }


END { #message de fin
 
    print "Happy end++" > "/dev/stderr"
 
}

