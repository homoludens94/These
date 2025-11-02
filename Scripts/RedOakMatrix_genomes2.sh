#!/bin/bash

#creation de la liste ordonnée

awk 'NR>1' listGenomes.csv | sort -k 2 | tr " " "_" | sort -k 3 -n  > tidy_list.csv



awk '
    ## initialisation des  variables nécessaires
    BEGIN{i = 1; famille=""; e=1; w=1; s=1; cahinedeb=""} 
    
    ## Lecture du premier fichier
    NR == FNR { 
        tab_ord[NR]  = $1 # récuperation des noms de génomes triés par famille
        split($1, z, ".");
        dico_genome_famille[z[1]] = $2 #association génome famille

        if (famille != $2){
            dico_count_genome[$2] = 1
            tab_fam[w] = $2 # tableau ordonné par famille
            dico_famille[$2, 1] = $1 # tableau deux dimensions contenant pour chaque famille les génomes associés
            e = 2
            w += 1
            famille = $2
        } else {
            dico_famille[$2, e] = $1
            dico_count_genome[$2] += 1
            e += 1
        }
        
        next;
    } 

    #lecture de la matrice RedOak
    {
        
        if(match($0, /:/) == 0){ # si on n est pas sur la matrice
            split($1, z, ".");
            tab_norm_genome[i] = z[1]
            #print "---", z[1], tab_norm_genome[i], dico_genome_famille[tab_norm_genome[i]]
            #tab_norm_genome[i] = $1 # récuperation des noms de génomes ordonnés normalement sans tri
            $1 = "#"z[1]"="dico_genome_famille[tab_norm_genome[i]]#":"dico_count_genome[dico_genome_famille[tab_norm_genome[i]]] # réecriture du nom de génome + famille
            print $1 # affichage de la modif
            
            i += 1 # compteur du nombre de génomes
        }
        else{ # si on est sur une ligne de matrice
            if(cahinedeb == ""){
                for(f in tab_fam){
                    cahinedeb=cahinedeb"#"tab_fam[f]":"dico_count_genome[tab_fam[f]]"\n"
                }
                print cahinedeb
            }
            
            split($0, a, ":") # split pour recuperer la partie matrice
            split(a[2], b, " ") # split pour stocker chaque colonne dans un tableau
            cpt_genome=0
            k=match(a[1], /([0-9]+)/)
            #print a[1]" "k
            valeur_entre_parenthese=substr(a[1], RSTART, RLENGTH)
            #print valeur_entre_parenthese
            if(valeur_entre_parenthese>1 && valeur_entre_parenthese<67){
                # parcours pour associer chaque valeur au nom de génome normaux
                for (e=2; e<i; e++){
                    dico2[tab_norm_genome[e-1]] = b[e]

                    cpt_genome+=1
                }

                # rérangement de la matrice selon le tri par famille
                chaine=""
                for(e in tab_ord){ 
                    chaine = chaine" "dico2[tab_ord[e]]
                }
                #print a[1]" :"chaine
                tab_kmer[s] = a[1]
                s+=1

                #suppression des parenthese
                gsub("\\(","",a[1])
                gsub("\\)","",a[1])
                
               
                chaine=a[1]
                for(f in tab_fam){
                    compteur_inter=0;
                    compteur_union=0;
                    union_found = 0 # pour savoir si une union a été trouvée
                    inter_not_found = 0 # même chose pout l''intersection
                    nb_occ=0
                    x=1
                    while( dico_famille[tab_fam[f], x] ){
                        if(dico2[dico_famille[tab_fam[f], x]] == 1 && union_found == 0){
                            compteur_union += 1
                            union_found = 1
                        }

                        if( dico2[dico_famille[tab_fam[f], x]] == 0 && inter_not_found == 0){
                            inter_not_found = 1
                        }

                        if(dico2[dico_famille[tab_fam[f], x]] == 1){
                            nb_occ += 1
                        }
                        x += 1
                    }

                    if(inter_not_found == 0){
                        compteur_inter += 1
                    }
                 
        	 	   #print a[1]" :\n\t"tab_fam[f]":\n\t\tunion : "compteur_union"\n\t\tintersec : "compteur_inter"\n\t\tnb_occurence : "nb_occ
                   percent=nb_occ/dico_count_genome[tab_fam[f]]
                   #print a[1]"\t\t"tab_fam[f]"\t\t"compteur_union"\t\t"compteur_inter"\t\t"nb_occ	
                   chaine=chaine"\t\t""compteurs("compteur_union"/"compteur_inter"/"nb_occ"/"percent*100") "tab_fam[f]

                   #print a[1]"\t\tcompteures("tab_fam[f]"\t\t"compteur_union"\t\t"compteur_inter"\t\t"nb_occ   	
        	   	}
                print chaine
                #print "NB_genome : "cpt_genome
		print "\n"
            }
        }   
        
    }' tidy_list.csv example_matrix

#kmer [tab] 20 [tab] compteurs(union/intersection/nbr occurences) famille 1 [tab] compteurs famille 2 [tab] compteurs famille 3
