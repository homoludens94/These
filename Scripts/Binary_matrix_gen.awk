#!/usr/bin/gawk --exec
# Binary_matrix_gen.awk
# This script generates a k-mer matrix of species membershiping from RedOak output.
# The generated binary matrix is UpSetR compliant.
#  Binary_matrix_gen.awk \
#   --membership-file listGenomes.csv
#   --presence-threshold 80% --presence-label 1 \
#   --absence-threshold 20%  --absence-label -1 \
#   --undetermined-label 0 \
#   --output resultat.output \
#   rice_variability_example
#
#  Binary_matrix_gen.awk --help
#  Binary_matrix_gen.awk --version

# simply assign the program name and its version to the variables
# PROGRAM_NAME and PROGRAM_VERSION respectively
function setProgramNameAndVersion() {
  PROGRAM_NAME = gensub(/^(.*\/)?([^\/]+)$/, "\\2", "g", ENVIRON["_"])
  PROGRAM_VERSION="0.0.0"
  if (!PROGRAM_NAME) {
    PROGRAM_NAME = "Binary_matrix_gen"
  }
}

# Set the parameter's default values.
function setDefaultParameters() {
  PRESENCE_THRESHOLD = parseThreshold("100%")
  ABSENCE_THRESHOLD = parseThreshold("0%")
  PRESENCE_LABEL = "1"
  ABSENCE_LABEL = "-1"
  UNDETERMINED_LABEL = "0"
  MEMBERSHIP_FILE = ""
  INPUT_FILE = ""
  OUTPUT_FILE = "/dev/stdout"
}

# Build and return a string of length 'len' using character 'char'.
function makeString(char, len,     s) {
  s = ""
  for (i = 0; i < len; ++i) {
    s = s char
  }
  return s
}


# Print the program version to standard error output.
#
# If a (non empty) exit_code parameter is given, then exit with the
# given code.
function version(exit_code) {
  print PROGRAM_NAME " version " PROGRAM_VERSION "\n"                   \
    "\n"                                                                \
    "  Copyright © 2021      -- LIRMM / CNRS / UM / CIRAD\n"            \
    "                           (Laboratoire d'Informatique, de Robotique et de\n" \
    "                           Microélectronique de Montpellier /\n"   \
    "                           Centre National de la Recherche Scientifique /\n" \
    "                           Université de Montpellier /\n"          \
    "                           Centre de coopération Internationale en\n" \
    "                           Recherche Agronomique pour le Développement)\n" \
  > "/dev/stderr"

  if (exit_code) {
    exit(exit_code)
  }
}

# Print the program usage to standard error output.
#
# If a (non empty) message parameter is given, then print the message
# in an ASCII art box as a preamble, then exits with the code 1,
# otherwise exits with the code 0.
#
# Variables l, s and i are assumed to be local (following the gawk
# coding standard explained in the documentation)
function usage(message,     l, s, i) {
  if (message) {
    message = "Error: " message
    l = length(message)
    s = makeString("#", l + 4)
    printf("\n%s\n# %s #\n%s\n\n", s, message, s) > "/dev/stderr"
  }
  version()
  print "Usage: " PROGRAM_NAME " [options] [--] <file>\n"               \
    "\n"                                                                \
    "Where available options are:\n"                                    \
    "  --membership-file <file> | -m <file>   Set the file containing membership\n" \
    "                                         informations for each of the genomes\n" \
    "                                         (mandatory).\n"           \
    "  --presence-threshold <V> | -p <V>       Set the threshold above which a k-mer\n" \
    "                                         is assumed to be present in the group\n" \
    "                                         (default: 100%).\n"       \
    "  --absence-threshold <V> | -p <V>       Set the threshold below which a k-mer\n" \
    "                                         is assumed to be abssent from the group\n" \
    "                                         (default: 0%).\n"         \
    "  --presence-label <str> | -P <str>      Set the label string to display for\n" \
    "                                         denoting present k-mers (default: '1').\n" \
    "  --absence-label <str> | -A <str>       Set the label string to display for\n" \
    "                                         denoting absent k-mers (default: '-1').\n" \
    "  --undetermined-label <str> | -U <str>  Set the label string to display for\n" \
    "                                         denoting k-mers that are neither present\n" \
    "                                         or absent (default: '0').\n" \
    "  --output <file> | -o <str>             Set the output file (default to standard\n"\
    "                                         output).\n"               \
    "\n"                                                                \
    "The threshold values must be expressed either as a real value in the range [0; 1]\n" \
    "or as a percentage (followed by the '%' sign).\n"                     \
    "\n"                                                                \
    "After the optional '--', the remaining arguments is considered as the input file\n" \
    "(helpful for file starting with a dash).\n"                        \
    "\n"                                                                \
    "Other usages:\n"                                                   \
    "  " PROGRAM_NAME " --version\tDisplay the program version then exit.\n" \
    "  " PROGRAM_NAME " --help\tDisplay this help then exit.\n"         \
    > "/dev/stderr"
  exit(message ? 1 : 0)
}

# Parse the given value and returns the expected floating point value.
#
# The given value can be expressed either as a real value in the range
# [0; 1] or as a percentage (followed by the '%' sign) in the range
# [0; 100].
#
# If the conversion succeed, the returned value is in the range [0;1],
# otherwise an error message is output and the program stops.
function parseThreshold(value) {
  if (value ~ /%$/) {
    v = substr(value, 0, length(value) - 1) / 100.0
  } else {
    v = value
  }
  if ((v < 0) || (v > 1)) {
    usage("Threshold value '" value "' can't be parsed")
  }
  return v
}

# Parse the program command line arguments and set the corresponding
# parameters as well as the files to analyze.
#
# The parameter names follows their associated long option
# name. Please find their description in the usage message and their
# name in the setDefaultParameters() function.
#
# If something fails during parameter initialisation, then an error
# message is printed on the standard error output and the program
# exits with the code 1.
function parseArgs() {
  i = 1
  while (i < ARGC) {
    switch (ARGV[i]) {
    case "--membership-file":
    case "-m":
      if (i + 1 == ARGC) {
        usage("Argument " ARGV[i] " requires an argument")
      }
      MEMBERSHIP_FILE = ARGV[i + 1]
      delete ARGV[i++]
      delete ARGV[i++]
      break
    case "--presence-threshold":
    case "-p":
      if (i + 1 == ARGC) {
        usage("Argument " ARGV[i] " requires an argument")
      }
      PRESENCE_THRESHOLD = parseThreshold(ARGV[i + 1])
      delete ARGV[i++]
      delete ARGV[i++]
      break
    case "--absence-threshold":
    case "-a":
      if (i + 1 == ARGC) {
        usage("Argument " ARGV[i] " requires an argument")
      }
      ABSENCE_THRESHOLD = parseThreshold(ARGV[i + 1])
      delete ARGV[i++]
      delete ARGV[i++]
      break
    case "--presence-label":
    case "-P":
      if (i + 1 == ARGC) {
        usage("Argument " ARGV[i] " requires an argument")
      }
      PRESENCE_LABEL = ARGV[i + 1]
      delete ARGV[i++]
      delete ARGV[i++]
      break
    case "--absence-label":
    case "-A":
      if (i + 1 == ARGC) {
        usage("Argument " ARGV[i] " requires an argument")
      }
      ABSENCE_LABEL = ARGV[i + 1]
      delete ARGV[i++]
      delete ARGV[i++]
      break
    case "--undetermined-label":
    case "-U":
      if (i + 1 == ARGC) {
        usage("Argument " ARGV[i] " requires an argument")
      }
      UNDETERMINED_LABEL = ARGV[i + 1]
      delete ARGV[i++]
      delete ARGV[i++]
      break
    case "--output":
    case "-o":
      if (i + 1 == ARGC) {
        usage("Argument " ARGV[i] " requires an argument")
      }
      OUTPUT_FILE = ARGV[i + 1]
      delete ARGV[i++]
      delete ARGV[i++]
      break
    case "--version":
    case "-v":
      delete ARGV[i++]
      version(0)
      break
    case "--help":
    case "-h":
      delete ARGV[i++]
      usage()
      break
    case "--":
      i = ARGC
    default:
      if (ARGV[i] ~ /^-/) {
        usage("Unrecognized option '" ARGV[i] "'")
      }
      if (!INPUT_FILE) {
        INPUT_FILE = ARGV[i]
        delete ARGV[i++]
      } else {
        usage("The program requires exactly one input file and you already provided file '" INPUT_FILE "'")
      }
    }
  }

  if (!INPUT_FILE) {
    usage("The program requires an input file")
  }

  if (!MEMBERSHIP_FILE) {
    usage("The program requires a membership file")
  }

  if (ABSENCE_THRESHOLD > PRESENCE_THRESHOLD) {
    usage("The absence threshold (" ABSENCE_THRESHOLD ") should be less than or equal to the presence threshold (" PRESENCE_THRESHOLD")")
  }

  ARGV[1] = MEMBERSHIP_FILE
  ARGV[2] = INPUT_FILE
}

# Display a formatted warning message on the standard error output.
function warningMessage(msg) {
  print FILENAME ":" FNR ":Warning:" msg ":'" $0 "'" > "/dev/stderr"
}

# Display a formatted error message on the standard error output then
# exits with code 2.
function errorMessage(msg) {
  print FILENAME ":" FNR ":Errorarning:" msg ":'" $0 "'" > "/dev/stderr"
  exit(2)
}

# Returns a JSON string representation of a mixed type value.
function toJson(value,       indent, str, str_indent, i) {
  indent = 0 + indent
  if (isarray(value)) {
    str_indent = ""
    for (i = 0; i < indent; ++i) {
      str_indent = str_indent "  "
    }
    str = "{\n"
    for (v in value) {
      str = str str_indent "  " v ":" toJson(value[v], indent+1)
    }
    str = str str_indent "}"
  } else {
    str = "'" value "'"
  }
  return str ",\n"
}

# Update the memberships array with the given values (one line of the
# membership file.
function processMembershipRecord() {
  genome_id = $1
  family_id = $2
  family_rank = $3
  gsub(/\..*$/, "", genome_id)
  if (memberships["Genomes"][genome_id]) {
    warningMessage("genome id " genome_id " has already been registered and assigned to family '" memberships["Genomes"][genome_id] "'")
  } else {
    memberships["Genomes"][genome_id] = family_id
    if (memberships["Family"][family_id]["Rank"]) {
      if (memberships["Family"][family_id]["Rank"] != family_rank) {
        warningMessage("family " family_id " has already been registered and assigned to rank " memberships["Family"][family_id]["Rank"])
      }
    } else {
      memberships["Family"][family_id]["Rank"] = family_rank
    }
  }
}

# Process a given genome header line.
#
# The current genome id is pushed on the 'genomes' array and if its
# membership assignation is not found, then it is affected to the "not
# assigned" fake family.
function processRedoakHeaderLine() {
  genome_id = $1
  gsub(/\..*$/, "", genome_id)
  genomes[genomes_length++] = genome_id
  if (memberships["Genomes"][genome_id]) {
    family_id = memberships["Genomes"][genome_id]
    memberships["Family"][family_id]["Count"]++
  } else {
    not_assigned = "not assigned"
    warningMessage("genome '" genome_id "' was not found in membership file '" MEMBERSHIPS "'. It will be assigned to the special '" not_assigned "' family.")
    family_order[-1] = not_assigned
    memberships["Family"][not_assigned]["Rank"] = -1
    memberships["Family"][not_assigned]["Count"]++
    memberships["Genomes"][genome_id] = not_assigned
  }
  print "# " genome_id ":" memberships["Genomes"][genome_id] >> OUTPUT_FILE

}

# Print the family statistics on output
function printFamilyStatistics() {
  s = makeString("#", 80)
  hdr = "#kmer\tnb_present\tnb_absent\tnb_undetermined\tscore"
  print "#\n" \
    s \
    "\n#" \
    >> OUTPUT_FILE
  for (i in family_order) {
    family_id = family_order[i]
    print "# " family_id ":" memberships["Family"][family_id]["Count"] >> OUTPUT_FILE
    hdr = hdr "\t" family_id
  }
  print "#\n"                                   \
    s "\n"                                      \
    hdr                                         \
    >> OUTPUT_FILE
}

# Print a progress bar of width 'width' filled at 'value' %
function printProgress(value, width) {
  if (!width) {
    width = 70
  }
  v = value * width
  v = int(v)
  s1 = makeString("=", v)
  s2 = makeString(" ", width - v)
  printf("\033[s[%s%s] %3d%%\033[u", s1, s2, value*100)  > "/dev/stderr"
}

# Process a RedOak matrix line to compute if the kmer is considered as
# present, absent or undetermined, then print the result to output.
function processRedoakBodyLine() {
  kmer = $1
  count = $2
  count = gensub(/^\((.*)\):$/, "\\1", "g", count)
  if (!(FNR % 1000000)) {
    # Each 1000000 we will use the kmer to approximate progression.
    delete a
    split(toupper(kmer), a, "")
    max_total = 1
    progress = 0
    nb_letters = (length(a) <= 16 ? length(a) : 16)
    nb_letters = length(a)
    for (i = 1; i <= nb_letters; ++i) {
      progress *= 4
      max_total *= 4
      progress += (a[i] == "A" ? 0 : (a[i] == "C" ? 1 : (a[i] == "G" ? 2 : 3)))
    }
    progress /= max_total
    printProgress(progress)
  }
  if ((count > 1) && (count < genomes_length)) {
    nb_present = nb_absent = nb_undetermined = 0
    delete scores
    for (f in memberships["Family"]) {
      scores[f] = 0
    }
    for (i = 0; i < genomes_length; ++i) {
      genome_id = genomes[i]
      family_id = memberships["Genomes"][genome_id]
      scores[family_id] += $(i+3)
    }
    str = ""
    for (f in memberships["Family"]) {
      scores[f] /= memberships["Family"][f]["Count"]
      if (scores[f] >= PRESENCE_THRESHOLD) {
        str = str "\t" PRESENCE_LABEL
        ++nb_present
      } else {
        if (scores[f] <= ABSENCE_THRESHOLD) {
          str = str "\t" ABSENCE_LABEL
          ++nb_absent
        } else {
          str = str "\t" UNDETERMINED_LABEL
          ++nb_undetermined
        }
      }
    }
    if (nb_present && nb_absent) {
      # Absolute value of the score is:
      #
      #   min(nb_absent, nb_present) / (nb_absent + nb_present).
      #
      # If the minimum between nb_absent and nb_present is nb_absent,
      # then score is negative otherwise it is positive.
      #
      # Score is in the range [-0.5; 0.5[ (by definition).
      #
      # The closer to 0 the score, the most insteresting the k-mer is.
      #
      # A negative score means that a missing k-mer is discriminant,
      # whereas a positive score means that a present k-mer is
      # discriminant.
      signed_min = nb_present < nb_absent ? nb_present : -nb_absent
      score = signed_min / (nb_absent + nb_present)
      # mean = (nb_present - nb_absent) / (nb_present + nb_absent + nb_undetermined)
      # stddev = sqrt((nb_present + nb_absent) / (nb_present + nb_absent + nb_undetermined) - mean*mean)
      print kmer "\t" nb_present "\t" nb_absent "\t" nb_undetermined "\t" score str >> OUTPUT_FILE
    }
  }

}

# Program initialisation
#
# Once initialized, the first file to process is the membership file
# and the second one the input file.
BEGIN {
  setProgramNameAndVersion()
  setDefaultParameters()
  parseArgs()
  print "\nStart of " PROGRAM_NAME " version " PROGRAM_VERSION "\n"     \
    "on " strftime("%F %T%z") "\n"                                      \
    > "/dev/stderr"
}

# Custom initialisation according to the file being processed.
#
# For the membership file, the field separator is set to tabulation
# and any existing 'memberships' array is destroyed.
#
# For the input file, the field separator is set to space and any
# existing 'genomes' array is destroyed (and a variable
# 'genomes_length' to store its size is set to 0).
BEGINFILE {
  print "Analyzing file '" FILENAME "'" > "/dev/stderr"
  if (FILENAME == MEMBERSHIP_FILE) {
    FS = "\\t"
    delete memberships["Genomes"]
    delete memberships["Family"]
  } else {
    if (FILENAME == INPUT_FILE) {
      printProgress(0)
      FS = " "
      delete genomes
      genomes_length = 0
      s = makeString("#", 80)
      print s "\n"                                                      \
        "# Generated by " PROGRAM_NAME " version " PROGRAM_VERSION "\n" \
        "# on " strftime("%F %T%z") "\n"                          \
        "# Setting used:\n"                                       \
        "# - membership file:\t'" MEMBERSHIP_FILE "'" "\n"         \
        "# - input file:\t\t'" INPUT_FILE "'" "\n"                   \
        "# - presence label:\t'" PRESENCE_LABEL "'" "\n"           \
        "# - undetermined label:\t'" UNDETERMINED_LABEL "'" "\n"   \
        "# - absence label:\t'" ABSENCE_LABEL "'" "\n"                  \
        "# - presence threshold:\t" (PRESENCE_THRESHOLD * 100) "%" "\n" \
        "# - absence threshold:\t" (ABSENCE_THRESHOLD * 100) "%" "\n"   \
        "#\n"                                                           \
        s                                                              \
        "#\n"                                                          \
        "#"                                                            \
        > OUTPUT_FILE
    } else {
      print "This looks like a bug!\n"                    \
        " - FILENAME is:        '" FILENAME "'\n"         \
        " - MEMBERSHIP_FILE is: '" MEMBERSHIP_FILE "'\n"  \
        " - INPUT_FILE is:      '" INPUT_FILE "'\n"       \
        "Please contact the authors !"                    \
        > "/dev/stderr"
      exit(3)
    }
  }
}

# Compute the 'family_order' array after the membership file analyzis.
ENDFILE {
  if (FILENAME == MEMBERSHIP_FILE) {
    # A way to see the result of the MEMBERSHIP_FILE analyzis
    # print "memberships:" toJson(memberships) > "/dev/stderr"
    delete family_order
    for (f in memberships["Family"]) {
      r = memberships["Family"][f]["Rank"]
      if (family_order[r]) {
        errorMessage("family rank for " f " is " r ", but it is already assigned to family " family_order[r])
      }
      family_order[r] = f
    }
  } else {
    printProgress(1)
    print > "/dev/stderr"
  }
  print "End of file '" FILENAME "' analyzis" > "/dev/stderr"
}

# Membership file analysis
#
# Once analyzed, the memberships array should have two main entries:
#
# - memberships["Genomes"], where each sub entry corresponds to each genome
# and its associated value is its membership family.
#
# - memberships["Family"], where each sub entry corresponds to each
# family and its associated values is a pair with a field named "Rank"
# that corresponds to the associated rank in the file (third value)
# and a field named "Count" that stores the number of genomes that
# belong to this family.
(FILENAME == MEMBERSHIP_FILE) {
  if (!/^#/) {
    if (NF == 3) {
      processMembershipRecord()
    } else {
      warningMessage("Line is badly formatted")
    }
  }
}

# RedOak Matrix analysis
(FILENAME == INPUT_FILE) {
  if (NF > 0) {
    if (NF == 1) {
      if (done) {
        errorMessage("File format doesn't respect RedOad output")
      }
      processRedoakHeaderLine()
    } else {
      if (NF == genomes_length + 2) {
        if (!done) {
          printFamilyStatistics()
          done = 1
        }
        processRedoakBodyLine()
      } else {
        errorMessage("Line is badly formatted. There is " NF " columns while " (genomes_length + 2) " columns are expected")
      }
    }
  }
}

# Just write some informations to clearly show the program has ended
END {
  print "\nThat's All, Folks!!!\n" > "/dev/stderr"
  s = makeString("#", 80)
  print s "\n"                                                          \
    "#\n"                                                               \
    "# End of generation on " strftime("%F %T%z") "\n"                  \
    "#\n"                                                               \
    s                                                                   \
  >> OUTPUT_FILE
}
