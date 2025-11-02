#!/bin/bash

#Ce script permet de générer une matrice binaire pour UpSetR à partir de la sortie de RedOakMatrix_genomes2.sh ("rice_variability_example").
#Test: mettre le fichier "rice_variability_example" dans le même répertoire.

SEUIL1=$2
SEUIL2=$3

if [ $# -eq 0 ]; then
    echo -e "\n $0 <fichier> <seuil1> <seuil2>\n\n"

    echo -e "Ce programme permet de générer une matrice binaire à partir des % de présence absence de k-mers afin de générer les plots UpsetR. Les valeurs des seuils sont comprises entre 0-100.\nPour faire le test placer le fichier rice_variability_example dans le même répertoire.\n"

    echo -e "Test: ./Binary_matrix_gen.sh rice_variability_example 0 100 "
    exit 0
fi;

if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo -e "\n $0 <fichier> <seuil1> <seuil2> \n\n"
    echo -e "Ce programme permet de générer une matrice binaire à partir des % de présence absence de k-mers afin de générer les plots UpsetR. Les valeurs des seuils sont comprises entre 0-100.\nPour faire le test placer le fichier rice_variability_example dans le même répertoire.\n "

    echo -e "Test: ./Binary_matrix_gen.sh rice_variability_example 0 100 "


    exit 0
fi


cat $1 | tr -d "(" | tr -d ")" | awk -v seuil1="$SEUIL1" -v seuil2="$SEUIL2" 'BEGIN{entete="kmer"; deb=0;}{

    if(substr($0, 1, 1) == "#" && match($0, /=/) == 0){ #récuperation des noms de familles pour les positionner en entête des colonnes
        split($0, a, ":");
        dic[a[1]]=a[1]; 
        entete=entete"\t"a[1]

    }
    else if(length($0)>1 && substr($0, 1, 1) != "#"){
        if(deb==0){
            print entete
            deb=1
        }

        split($0 , b, " "); 
        
        line=b[1]
        i=3
        while(b[i]){
            split(b[i], c, "/"); #split pour traiter les %
            ok=0
            if(c[4]>seuil1){ #si le pourcentage de présence de k-mer est > au seuil 1 
                e=3
                while(b[e]){ #reparcours de la matrice pour vérifier l''absence du k-mer
                    split(b[e], c2, "/"); 
                    if(c2[4]<seuil1 && ok != 1){   
                        line=line"\t"1  
                        ok=1
                    }
                    e += 1
                }
            }


            if(c[4]>seuil2 && ok==0){
                e=3
                while(b[e]){
                    split(b[e], c2, "/"); 
                    if(c2[4]<seuil2 && ok !=2){ 
                        line=line"\t"1
                        ok=2
                    }
                    e += 1
                }

                if (ok != 2){
                    line=line"\t"0
                }
            }
            else if(ok != 1){
                line=line"\t"0
            }
            i+=1
        }
        
        print line #affichage de la matrice
    }
}'
