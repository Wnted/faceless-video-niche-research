#!/usr/bin/env bash
# apt-get update + install with short time limits, for the workflows: bash scripts/apt_install.sh ffmpeg [more packages]
# On 2026-12-23 the package mirror hung: apt steps of 551 and 587 s, cancelled by hand, and one of 402 s (normal: about 15 s).
# Limits: 2, 4 and 5 minutes, so 11 at most. APT_LIMITS="300 300" changes them (large packages).
# From the second try on without the Azure mirror (/etc/apt/apt-mirrors.txt lists others). Finished downloads are kept.
SUDO=$([ "$(id -u)" = 0 ] || echo sudo); LIST=${APT_MIRRORS:-/etc/apt/apt-mirrors.txt}; n=0
OPT="-o Acquire::Retries=2 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o DPkg::Lock::Timeout=60"
for limit in ${APT_LIMITS:-120 240 300}; do
  n=$((n + 1)); end=$((SECONDS + limit))
  $SUDO timeout -k 10 "$limit" apt-get $OPT update -qq &&
    $SUDO timeout -k 10 $((end - SECONDS > 20 ? end - SECONDS : 20)) env DEBIAN_FRONTEND=noninteractive apt-get $OPT install -y -qq "$@" && exit 0
  echo "::warning::apt-get try $n failed or took longer than $limit s"
  $SUDO timeout -k 10 60 dpkg --configure -a  # a try that was stopped in the middle of the installation
  if [ -f "$LIST" ] && grep -v azure "$LIST" | grep -q http; then $SUDO sed -i /azure/d "$LIST"; fi
  sleep 3
done
echo "::error::apt-get could not install: $*"; exit 1
