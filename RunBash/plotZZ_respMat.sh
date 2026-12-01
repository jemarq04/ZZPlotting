#!/bin/bash

source Utilities/BashArgParse.sh
#@opt -h/--help
#@optdesc Print help and exit
#@opt -c/--channels "CHANNEL [CHANNEL ...]"
#@optdesc Channel(s) to plot (default: all)
#@opt --variables VAR,VAR,...
#@optdesc Comma-separated response matrices to plot (default: Mass)
#@arg year
#@argdesc The year for the analysis
#@arg infile
#@argdesc Path for input Combine histogram file (from setupZZCombineRun3.py) with response matrices

optstring="h/help*,c/channels:,/variables:"
channels="all"
extra_vars=""

parse_args "$0" "$optstring" 1 "$@"
eval set -- "$PARSED"

[[ -n $variables ]] && extra_vars="$extra_vars -b $variables"

year=$1
infile=$2
analysis="ZZ4l$year"
[[ ! -f $infile ]] && die "invalid file: $infile"

for channel in $channels; do
  echo Plotting channel $channel
  if [[ $channel = all ]]; then
    ./plotResponseMat.py --preliminary -a $analysis -y $year $infile $extra_vars
  else
    ./plotResponseMat.py --preliminary -a $analysis -y $year $infile $extra_vars -c $channel
  fi
done
