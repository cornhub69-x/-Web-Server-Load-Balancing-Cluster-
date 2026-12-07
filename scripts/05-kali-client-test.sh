#!/usr/bin/env bash
# Run on Kali Linux (CLIENT01) — adjust IFACE to match your VMnet1 Host-Only interface
IFACE="${1:-eth0}"

echo "[*] Configuring $IFACE -> 192.168.131.50/24"
sudo ip addr flush dev "$IFACE"
sudo ip addr add 192.168.131.50/24 dev "$IFACE"
sudo ip link set "$IFACE" up

if ! grep -q "www.seccluster.local" /etc/hosts; then
  echo "192.168.131.100 www.seccluster.local" | sudo tee -a /etc/hosts
fi

echo "[*] Testing NLB VIP (300 requests, Connection: close)..."
for i in $(seq 1 300); do
  curl -s -H "Connection: close" http://www.seccluster.local/whoami.txt
  echo ""
done | sort | uniq -c
