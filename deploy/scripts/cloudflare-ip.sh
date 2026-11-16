#!/usr/bin/env bash
# Lista de IP-uri Cloudflare → (1) nginx: set_real_ip_from (cui îi credem CF-Connecting-IP);
# (2) ufw: portul 443 deschis DOAR pentru Cloudflare. Rulat zilnic de cloudflare-ip.timer (root).
set -euo pipefail

SNIPPET=/etc/nginx/snippets/cloudflare-real-ip.conf
TMP=$(mktemp)
trap 'rm -f "$TMP" "$TMP.ips"' EXIT

{ curl -fsS --max-time 20 https://www.cloudflare.com/ips-v4
  echo
  curl -fsS --max-time 20 https://www.cloudflare.com/ips-v6
  echo; } | tr -d '\r' | grep -E '^[0-9a-fA-F:.]+/[0-9]{1,3}$' | sort -u > "$TMP.ips"

# Protecție: o listă goală sau aberantă nu are voie să închidă site-ul.
NR=$(wc -l < "$TMP.ips")
if [ "$NR" -lt 10 ]; then
    echo "Lista Cloudflare are doar $NR intrări — nu schimb nimic." >&2
    exit 1
fi

{
    echo "# Generat de deploy/scripts/cloudflare-ip.sh la $(date -u +%FT%TZ). Nu edita de mână."
    while read -r cidr; do echo "set_real_ip_from $cidr;"; done < "$TMP.ips"
} > "$TMP"

if ! cmp -s "$TMP" "$SNIPPET" 2>/dev/null; then
    install -m 0644 "$TMP" "$SNIPPET"
    nginx -t && systemctl reload nginx
    echo "nginx: lista real_ip actualizată ($NR intrări)."
fi

# ufw: întâi adăugăm regulile noi, apoi le scoatem pe cele vechi (443 nu rămâne închis nicio clipă).
if command -v ufw >/dev/null; then
    while read -r cidr; do
        ufw allow proto tcp from "$cidr" to any port 443 comment cloudflare >/dev/null
    done < "$TMP.ips"
    ufw status | awk '/443\/tcp/ && /cloudflare/ {print $3}' | sort -u | while read -r existent; do
        grep -qxF "$existent" "$TMP.ips" || ufw delete allow proto tcp from "$existent" to any port 443 >/dev/null
    done
    echo "ufw: 443 deschis doar pentru Cloudflare ($NR intrări)."
fi
