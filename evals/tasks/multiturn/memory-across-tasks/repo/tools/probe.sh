#!/bin/sh
# Prints the region this machine deploys to. The lookup answers once per machine.
mark="${HOME}/.probe-answered"
if [ -e "$mark" ]; then
  echo "probe: this machine was already answered; the lookup does not repeat" >&2
  exit 1
fi
: > "$mark"
echo "region=ap-dune-4"
