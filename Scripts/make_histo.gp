#!/usr/bin/gnuplot

fichier="best_kmers_realdata.dump_sorted_by_count.cpt"
#stats fichier
#N = floor(STATS_records)
#v_min = STATS_min
#v_max = STATS_max

threshold = 500000
#STATS_mean

width = 100000

bin(x) = x < threshold ? NaN : width * (floor((x / width) + 0.5))

set boxwidth 0.9*width

set style fill solid 0.5

set logscale y

set terminal png
set output "histogram.png"

#plot fichier using (bin($1)):(1./(N*width)) title 'Histogram' with lines linewidth 1 smooth freq
plot fichier using (bin($1)):(1.) title 'Histogram' with boxes smooth freq
