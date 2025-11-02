#!/bin/bash

#creation 2 dicos : 1 avec toutes les possibilités ternaires avec 6 caracteres -> 728 possibilités et un 2 eme avec 0/-1/1. Je compare  avec la matrice si je trouve la combinaison je rajoute le poids

awk 'BEGIN{
    #construction du tableau à 728 possibilités
    tabe[0] = 0
    for(a=0; a<=728; a++){
        #calcul de la valeur décimale "a" en ternaire
        nbr=a;
        for(i=1; nbr > 0; i++)  
        {  
            tabe[i] = int(nbr%3);  
            nbr = int(nbr/3);  
        } 

        #encodage ternaire
        ternaire=tabe[length(tabe)-1]
        for(e=length(tabe)-2; e>0; e--)  
        {  
         ternaire=ternaire" "tabe[e];  
        }

        #construction des valeur possible 0/1/2 et -1/0/1
        n=split(ternaire, xc, " ");
        st=""; #pour 0/1/2
        yu=""; #pour -1/0/1
        diff=6-n; # pour compenser les 0 qui manque devant si la valeur ternaire = 1001 alors diff=6-4=2 donc il manque 2 zeros devant
        #commence par ajouter les 0 manquant ou -1 pour yu exemple du haut 00
        for(w=0; w<diff; w++){
            st=st":"0
            yu=yu":-1"
        }

        #ajout des valeur correspondante exemple du haut 001001
        for(w=1; w<=n; w++){
            st=st":"xc[w]
            yu=yu":"(xc[w]-1)
        }

        #pour supprimer les ":" du debut lol
        st = substr(st, 2, 5000)
        yu = substr(yu, 2, 5000)

        #ajout dans les dicos
        dico_comb2[st]=yu
        dico_comb3[yu]=a
    }

}
{
    #si on est sur les noms des familles
    if(substr($0, 1, 5) == "#kmer"){ #je vérifie si je suis sur la ligne k-mer
        n=split($0, sp, "\t");
        chain="#kmer"
        for(i=5; i<11; i++){ #affichage des familles col 5 --> 11
            chain=chain"\t"sp[i];
        }
        print chain
    }
    if(substr($0, 1, 1) != "#"){
        gsub(/\t/,":",$0)

        split($0, sp1, " ")
        t=sp1[2]
        split(t, sp2, ":")
        c=sp2[5]
        for(i=6; i<11; i++){
            c=c":"sp2[i]
        }

        val=dico_comb3[c]
        gsub(/:/,"\t",c)
        print $1"\t"c"\t<=>\t"val
    }
    
}' Matrix_input.txt > Binary_matrix_result.txt

#comptage des combinaison diff
cat Binary_matrix_result.txt | grep -E "[0-9]+$" -o | sort | uniq -c > BM_combination_count


awk -v family="indica" ' #recherche des k-mers par famille
{
    if(substr($0, 1, 5) == "#kmer"){
        n=split($0, sp, "\t");
        chain=""
        e=1 #indice table
        indice=0
        for(i=1; i<=n; i++){
            chain=chain"\t"sp[i];
            if(sp[i]==family){
                indice=i
                print s" --"i #indice de la famille en question
            }
            tab_family[e]=sp[i];
            e+=1;
        }
        print chain
    }

    if(substr($0, 1, 1) != "#"){
        n=split($0, sp, "\t");
        if(sp[indice] == "1"){
            print $0
}
    }
    
}' Binary_matrix_result.txt > indica_kmers
