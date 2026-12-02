#!/bin/bash
# usage: rec.sh capturefile cmd
f=$1; cmd=$2
{ echo "\$ $cmd"; bash -c "$cmd"; } > "$f" 2>&1
