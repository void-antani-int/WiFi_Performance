#!/bin/bash
HOST="<SERVER IP>"
MODE="[2wifi, hybrid, 2eth]"
PROTOCOL="[802.3, 802.11g/n]"
INTERFACE="<INTERFACE>"
SCENARIO="isolated_${MODE}_${PROTOCOL}_tcp_receive"
DIR="../measurements/$SCENARIO"
mkdir -p "$DIR"

ORIG_MTU=$(cat /sys/class/net/$INTERFACE/mtu)

for mtu in $(seq 500 100 1500); do
    echo "--- Testing MTU size: $mtu ---"
    sudo ip link set dev "$INTERFACE" mtu "$mtu"
    sleep 3
    
    PCAP_FILE="$DIR/${SCENARIO}_tcpdump_mtu${mtu}.pcap"
    JSON_FILE="$DIR/${SCENARIO}_gput_mtu${mtu}.json"

    timeout 25 iperf3 -c "$HOST" -R -J > "$JSON_FILE"
    sleep 5
done