#!/bin/sh
# Fetch the three official schedules from MFAT into source/.
set -eu
cd "$(dirname "$0")/../source"
B=https://www.mfat.govt.nz/assets/Trade-agreements/NZ-India-FTA
for f in 6.-Annex-2A-Schedules-of-Tarriff-Committments.pdf \
         7.-Appendix-2A-1-Schedule-of-Tariff-Committments-of-India.pdf \
         8.-Appendix-2A-2-Schedule-of-Tariff-Committments-of-New-Zealand.pdf; do
  curl -sfL -o "$f" "$B/$f"
done
cd .. && shasum -a 256 -c data/source-files.sha256
