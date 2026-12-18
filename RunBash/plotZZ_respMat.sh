#!/bin/bash

#./RunBash/plotZZ_respMat.sh -c "all eeee eemm mmee mmmm" --variables "" --polvariables Mass,CosThetaLeading,CosThetaSubleading,CosThetaStarLeading,RapidityDiff,dPhiOSll -o PolarizedResponseMatrices 2023 ../Analysis/VVAnalysis/CombineCardsUnfoldingTmp/ZZ4l2023.root

source Utilities/BashArgParse.sh
#@opt -h/--help
#@optdesc Print help and exit
#@opt -c/--channels "CHANNEL [CHANNEL ...]"
#@optdesc Channel(s) to plot (default: all)
#@opt -o/--outdir DIR
#@optdesc Name of selection group used for output directory (default: ResponseMatrices)
#@opt --variables VAR,VAR,...
#@optdesc Comma-separated response matrices to plot (default: Mass)
#@opt --polvariables VAR,VAR,...
#@optdesc Comma-separated response matrices to plot with polarized signal samples (default: None)
#@arg year
#@argdesc The year for the analysis
#@arg infile
#@argdesc Path for input Combine histogram file (from setupZZCombineRun3.py) with response matrices

optstring="h/help*,c/channels:,o/outdir:,/variables:,/polvariables:"
channels="all"
outdir="ResponseMatrices"
variables="Mass"
polvariables=""

parse_args "$0" "$optstring" 1 "$@"
eval set -- "$PARSED"

year=$1
infile=$2
analysis="ZZ4l$year"
[[ ! -f $infile ]] && die "invalid file: $infile"

if [[ -n $variables ]]; then
  for channel in $channels; do
    echo Plotting channel $channel

    [[ $channel = all ]] && tempvars="" || tempvars="-c $channel"
    ./plotResponseMat.py --preliminary --selection $outdir -a $analysis -y $year -b $variables $infile $tempvars
  done
fi

if [[ -n $polvariables ]]; then
  echo Plotting with polarized signal
  for channel in $channels; do
    echo Plotting channel $channel

    [[ $channel = all ]] && tempvars="" || tempvars="-c $channel"
    signal_groups="qqZZ-powheg,ggZZ,qqZZjj-ewk,HZZ-signal,ppZ0Z04l,ppZ0ZT4l,ppZTZT4l" # ppZTZ04l
    ./plotResponseMat.py --preliminary --selection $outdir -a $analysis -y $year -b $polvariables -s $signal_groups $infile $tempvars
  done
fi
