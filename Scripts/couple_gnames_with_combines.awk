#!/usr/bin/gawk --exec
#gawk -f [script] genome_names file2

function stop(code, msg) {
	if (msg) {
		print msg > "/dev/stderr"
	}
	exit_code = code #je postitionne la valeur code au code qui a été fourni
	exit exit_code
}

#fonction stop : si j'ai un message je l'affiche sur /dev/stdr : sortie error; et on positionne la variable exit_code à code

BEGIN {
	exit_code = 0 #si on apelle la fonction stop sans aurguments exit_code=0
}

END {
	if (exit_code) {
		exit; #si code non nul on sort
	}
}



function log_message(level, msg) { #fait un message avec un tag date. Et il ne sera affiché que si le niveau courant est <= au niveau de verbosité demandé
	tag = ""
	switch (level) {
		case 4:
		tag = "Debug"
		break
		case 3:
		tag = "Information"
		break
		case 2:
		tag = "Warning"
		break
		case 1:
		tag = "Error"
		break
		default:
		tag = "BUG"
	}
	tag = "[" strftime("%F %T %z") "] " tag ": "
	if (level <= VERBOSITY) { #affiché si le niveau est <= au niveau de verbosité demandé
		print tag msg > "/dev/stderr"
	}
}

BEGIN { #définition des constantes
	BUG_LEVEL = 0
	ERROR_LEVEL = 1
	WARN_LEVEL = 2
	INFO_LEVEL = 3
	DEBUG_LEVEL = 4
	VERBOSITY = WARN_LEVEL #par défaut je me mets à warn level
}


#On redefini error_message et bug_message comme une sort de raccourcis qui vont se rajouter en plus
function error_message(msg) {
	log_message(ERROR_MESSAGE, "Error while processing line " FNR ": '" $0 "'\n" msg) #FNR:donne le numéro de la ligne, $0=ligne entiere
}

function bug_message(msg) {
	log_message(BUG_MESSAGE, "Bug while processing line " FNR ": '" $0 "'\n" msg)
}

function update_verbosity(v) { #rajoute la valeur v a verbosity
	VERBOSITY += v #rajoute la valeur v a verbosity
	if (VERBOSITY > DEBUG_LEVEL) {
		VERBOSITY = DEBUG_LEVEL
	} else if (VERBOSITY < BUG_LEVEL) {
	VERBOSITY = BUG_LEVEL
} #permet d'etre toujours entre 0 et 4
}

# Useful functions
function parse_args() { #parse_args = traitement des arguments en ligne de commande
	nb_files = 0
	for (i = 1; i < ARGC; ++i) {
		switch (ARGV[i]) {
			case "--help":
			case "-h":
			usage() #affichage de la  fonction usage
			case "--verbose":
			case "-v":
			update_verbosity(+1) #incrémentation de 1 du niveau de verbosité
			delete ARGV[i];
			break;
			case "--quiet":
			case "-q":
			update_verbosity(-1) #dérementation du niveau de verbosité
			delete ARGV[i];
			break;
			case "--output":
			case "-o":
			delete ARGV[i];
			output_pattern = ARGV[++i];#je défini mon pattern comme étant mon prochain argument
			delete ARGV[i];
			output_split = (output_pattern ~ /%[ds]/)
			break;
			case "--keep-info":
			case "-k":
			delete ARGV[i];
			keep_info_pattern = ARGV[++i];
			delete ARGV[i];
			keep_info_split = (keep_info_pattern ~ /%[ds]/)
			break;
			case "--":
			delete ARGV[i];
			nb_files += (ARGC - i - 1)
			i = ARGC
			break;
			case /^-.*/:
			usage("Unkown option '" ARGV[i] "'.\nAborting!!!")
			default:
			++nb_files # nomre d'arguments qui sont des fichiers
		}
	}
	log_message(DEBUG_LEVEL, "output_pattern is set to '" output_pattern "'")
	output_split = (output_split || (nb_files == 1))
	log_message(DEBUG_LEVEL, "output_split is set to '" output_split "'")
	log_message(DEBUG_LEVEL, "keep_info_pattern is set to '" keep_info_pattern "'")
	keep_info_split = (keep_info_split || (nb_files == 1))
	log_message(DEBUG_LEVEL, "keep_info_split is set to '" keep_info_split "'")
	if (!nb_files) { #si on lance sans arguments
		usage(script_name " requires at least one input file to process.")
	}
}

BEGIN { #ligne 126
	output_pattern = "/dev/stdout"
	output_split = 0 # je ne splite pas la sortie
	keep_info_pattern = ""
	keep_info_split = 0
}


function usage(msg) {#fonction qui affiche le message d'usage
	orig_msg = msg
	msg = "\n  " script_name "\n"
	msg = msg "\n"
	msg = msg "SYNOPSIS\n"
	msg = msg "\n"
	msg = msg "  This script couples genome names from genome_names file to corresponding fields in best_kmers_realdata.dump_sorted file\n"
	msg = msg "  (file containing the most frequent binary combinations from Redoak matrix).\n"
	msg = msg " It outputs a modified dump file.\n"
	msg = msg "\n"
	msg = msg "  Usage: "script_name" [options] ../Data/genome_names ../Data/best_kmers_realdata.dump_sorted \n"
	msg = msg "\n"
	msg = msg "AVAILABLE OPTIONS\n"
	msg = msg "\n"
	msg = msg "  --output | -o    <file>  Filename to use instead of printing to standard\n"
	msg = msg "                           output.\n"
	msg = msg "  --quiet | -q             Do not print anything but error messages (no output\n"
	msg = msg "                           at all except bugs if this option appears twice or\n"
	msg = msg "                           more).\n"
	msg = msg "  --verbose | -v           Increase verbosity (cumulative option).\n"
	msg = msg "                           Many calls to --verbose and --quiet may lead to some\n"
	msg = msg "                           unexpected behavior.\n"
	msg = msg "  --help | -h              Display this help then exit.\n"
	msg = msg "\n"



	if (orig_msg) {
		msg = msg "Error: " orig_msg "\n"
	}

	stop(1, msg)

}
BEGIN {
	# Getting script name
	getline t < "/proc/self/cmdline"
	split(t,T,"\0")
	script_name = T[3]
	sub(".*/", "", script_name)

	# Initialize needed variables
	parse_args()
	cur_file_id = 0
}

function set_file_from_pattern(pattern, fname) {#remaplacement %d par identifiant du fichier, %s ar le nom du fichier entrant
	current = pattern
	if (pattern) {
		log_message(DEBUG_LEVEL, "Setting initial current filename to '" current "'")
		gsub(/%d/, cur_file_id, current)
		log_message(DEBUG_LEVEL, "Intermediate current filename is '" current "'")
		gsub(/%s/, fname, current)
		log_message(DEBUG_LEVEL, "Final current filename is '" current "'")
	}
	return current
}


BEGINFILE {
	++cur_file_id #a chaque debut de fichier incrémenation du nbr d fichier
	log_message(INFO_LEVEL, "Processing file '" FILENAME "' (" cur_file_id "/" nb_files ")")
	fname = FILENAME
	sub(".*/", "", fname) #recuperation du basename
	current_output = set_file_from_pattern(output_pattern, fname)
	current_keep_info = set_file_from_pattern(keep_info_pattern, fname)
	state = 0 #etat 0 : etat dans lequel je vais lire le nombre de génome que j'ai dans les fichiers de matrix
	if (VERBOSITY > ERROR_LEVEL) {#affichage des messages
		msg = "+ Processing file '" FILENAME "' (file " cur_file_id " out of " nb_files ")"
		if (current_output != "/dev/stdout") {
			msg = msg "\n  - Output result to '" current_output "'"
		}
		if (current_keep_info) {
			msg = msg "\n  - k-mer association with transaction ids saved in '" current_keep_info "'"
		}
		print msg > "/dev/stderr"
	}
}

ENDFILE {
	#total_nb_genomes += nb_genomes #on rajoute le nombre de génomes lus au nbr total de génomes
	msg = "All kmers from file '" FILENAME "' were processed.\n"
	if (output_pattern) {
		msg = msg "Formatted dataset written to file '" current_output "'.\n"
	}
	if (keep_info_pattern) {
		msg = msg "Conserved k-mers stored in file '" current_keep_info "'"
	}
	log_message(INFO_LEVEL, msg) # et affichage des informations
}



{ if (NR == FNR) {
	genomes_names[NR] = $0;
	next;
}
{
	if(substr($0, 1, 1) != "#"){
		chain = ""
		for(i=1; i<=length($1); i++){
			current_char = substr($1, i, 1);
			if(current_char == "1"){
				chain=chain" ["genomes_names[i]"] ";
			}

			else {
				chain=chain""0;
		}
	}
	print chain"\t"$2;
}

}}
BEGIN { #message de début
	log_message(INFO_LEVEL, "Starting " script_name)
	if (VERBOSITY > ERROR_LEVEL) {
		print "Processing the dump file containing most frequent combinations..." > "/dev/stderr"
	}
}

END { #message de fin
	log_message(INFO_LEVEL, "End of " script_name)
	if (VERBOSITY > ERROR_LEVEL) {
		print "Happy end++" > "/dev/stderr"
	}
}

