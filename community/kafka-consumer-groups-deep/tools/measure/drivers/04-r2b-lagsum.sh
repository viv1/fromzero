#!/bin/bash
# prints: file:line time sumLAG  (line = line of the time stamp)
for f in "$@"; do awk -v F="$(basename $f)" '/^[0-9][0-9]:[0-9][0-9]:[0-9][0-9]\.[0-9]+$/ {if(t!="")print F":"tl, t, (n?s:"no-table"); t=$0; tl=NR; s=0; n=0; next} /^lag-[0-9]/ {s+=$6; n++} END{if(t!="")print F":"tl, t, (n?s:"no-table")}' $f; done
