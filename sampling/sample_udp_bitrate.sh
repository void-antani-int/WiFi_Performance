#!/bin/bash
HOST="<SERVER IP>"
MODE="[2wifi, hybrid, 2eth]"
PROTOCOL="[802.3, 802.11g/n]"
INTERFACE="<INTERFACE>"
SCENARIO="isolated_${MODE}_${PROTOCOL}_udp_receive_bitrate"
DIR="../measurements/$SCENARIO"
mkdir -p "$DIR"
for b in $(seq 1 20 130); do
    echo "--- Testing Bitrate: ${b}M ---"
    PCAP_FILE="$DIR/${SCENARIO}_tcpdump_${b}.pcap"
    JSON_FILE="$DIR/${SCENARIO}_gput_${b}.json"
    timeout 25 iperf3 -c "$HOST" -u -b "${b}M" -l 1472 -R -J > "$JSON_FILE"
    sleep 5
done