#!/bin/sh
# Download the benchmark sources into bench/data/raw/ (not versioned, 45 MB).
# Each source, its license, and what is taken from it: see bench/SOURCES.md.
set -e
cd "$(dirname "$0")"
mkdir -p data/raw
cd data/raw
mkdir -p census insee geonames countries hatecheck

curl -sSL -o census/surnames-538.csv \
  https://raw.githubusercontent.com/fivethirtyeight/data/master/most-common-name/surnames.csv

curl -sSL -o insee/nat2022_csv.zip \
  https://www.insee.fr/fr/statistiques/fichier/7633685/nat2022_csv.zip
(cd insee && unzip -o -q nat2022_csv.zip)

curl -sSL -o geonames/cities15000.zip https://download.geonames.org/export/dump/cities15000.zip
(cd geonames && unzip -o -q cities15000.zip)

for f in LICENSE common-forenames-by-country.csv common-surnames-by-country.csv; do
  curl -sSL -o "countries/$f" "https://raw.githubusercontent.com/sigpwned/popular-names-by-country-dataset/main/$f"
done

curl -sSL -o hatecheck/hatecheck.csv \
  https://raw.githubusercontent.com/paul-rottger/hatecheck-data/main/test_suite_cases.csv
for l in arabic dutch french german hindi italian mandarin polish portuguese spanish; do
  curl -sSL -o "hatecheck/mhc_$l.csv" \
    "https://raw.githubusercontent.com/rewire-online/multilingual-hatecheck/main/MHC%20Final%20Cases/hatecheck_cases_final_$l.csv"
done
# Word frequency lists from OpenSubtitles (FrequencyWords by Hermit Dave, CC BY-SA 4.0): read by
# tools/holdable.mjs only, as a learning source, never as a measure.
mkdir -p learning/freq
for l in en fr de es pt it nl pl ru ar fi hu et sv hr sr bs ro uk cs tr ka mk is da el lt sq bg no \
    fa he ko ms id ca sl lv gl eu sk vi th zh_cn; do
  curl -sSL -o "learning/freq/${l}_50k.txt" \
    "https://raw.githubusercontent.com/hermitdave/FrequencyWords/master/content/2018/$l/${l}_50k.txt"
done
echo "sources ready"
