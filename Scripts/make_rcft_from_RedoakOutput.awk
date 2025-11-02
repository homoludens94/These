#!/usr/bin/gawk --exec
#gawk -f [script] [input]

#Processing RedOak output 

BEGIN {
  print "Let's start the mega script" > "/dev/stderr"
}

BEGINFILE {
  #Initializing variables
  print "Processing file '" FILENAME "'" > "/dev/stderr"
  #genome names
  printf("||DHX2|GLA4|GP104|GP124|GP22|GP295-1|GP39|GP3|GP51|GP536|GP540|GP551|GP567|GP62|GP640|GP669|GP677|GP72|GP761-1|GP772-1|GP77|HP103|HP119|HP13-2|HP14|HP263|HP274|HP314|HP327|HP362-2|HP383|HP38|HP390|HP396|HP407|HP44|HP45|HP486|HP48|HP492|HP517-1|HP577|HP91-2|HP98|IL9|Kasalath|Koshihikari|KY131|LG31|Nipponbare|UR28|W0123-1|W0128|W0141|W0170|W1687|W1698|W1739|W1754|W1777|W1943|W1979|W2012|W3078-2|W3095-2|W3105-1|WYG7|\n")
  #fca table structure 
  #nb_genomes = 0
  in_format = 1
}

((NF == 2) && in_format) {
  #string concatenation 
	if (match($0,/^\S*\s+(\S+)/, support)) {
		sup = support[1]
		print("|",sup,"|")
	
	} else {
	if (match($0,/^\S*/, comb)) {
		comb = comb [1]
		for(i=1; i <= length(comb); i++)
			printf("|%s", $(i + 2) > 0 ? "x" : "")
	}


	
#	for (i=1; i <= length($0); i++) {
		
#		printf("%s\n", comb[i])
#	}
	
	#printf("|%s", $1)
	
	#for (i = 1; i <= comb; i++){
	#	printf("|%s", $(i + 2) > 0 ? "x" : "")
	#}
}

  #++nb_genomes
	
	next
}

{
  print "Erreur à la ligne " NR " du fichier " FILENAME ": '" $0 "'" > "/dev/stderr"
}


