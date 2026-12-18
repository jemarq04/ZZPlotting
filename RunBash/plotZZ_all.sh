#!/bin/bash

for year in 2022 2023 2024 2025 Run3Combined; do
  ./RunBash/plotZZ.sh $year
  ./RunBash/plotZZ_pol.sh $year

  [[ $year = Run3Combined ]] && continue
  ./RunBash/plotZZ_fakes.sh $year
  ./RunBash/plotZZ_syst.sh $year
done
