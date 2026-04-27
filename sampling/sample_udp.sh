#!/bin/bash
HOST="<SERVER IP>"
MODE="[2wifi, hybrid, 2eth]"
PROTOCOL="[802.3, 802.11g/n]"
INTERFACE="<INTERFACE>"
SCENARIO="[isolated, noisy]_${MODE}_${PROTOCOL}_udp_receive"
DIR="../measurements/$SCENARIO"

mkdir -p "$DIR"

for l in $(seq 16 100 1517); do
    echo "--- Testing payload length: $l ---"
    PCAP_FILE="$DIR/${SCENARIO}_tcpdump_${l}.pcap"
    JSON_FILE="$DIR/${SCENARIO}_gput_${l}.json"
    timeout 20 iperf3 -c "$HOST" -u -l "$l" -b 0 -R -J > "$JSON_FILE"
    sleep 5
done