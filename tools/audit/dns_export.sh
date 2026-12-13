#!/usr/bin/env bash
# Read-only export of ywamsantacruz.com's PUBLIC DNS records, TLS certificate and HTTP behaviour.
# It changes nothing. A full zone export (every record, including ones we can't guess) still has to be downloaded
# from the DNS provider's dashboard before any change: see docs/CLOUDFLARE.md "Before you start".
#   bash tools/audit/dns_export.sh [domain] > audit/dns/public-records.txt
set -u
D=${1:-ywamsantacruz.com}
q() { dig +noall +answer +nottlid "$@" 2>/dev/null | sort; }
echo "# Public DNS records for $D (exported $(date -u +%FT%TZ) from $(hostname))"
echo "# Resolver: 1.1.1.1 and 8.8.8.8. Read-only lookups."
for t in SOA NS A AAAA CNAME MX TXT CAA DS DNSKEY HTTPS; do
  echo; echo "## $D $t"; q @1.1.1.1 "$D" "$t" | awk '$3=="SOA"{$5="(contact-email-redacted)."}1'
done
for h in www mail webmail email calendar drive docs sites apply give donate shop blog staging dev test admin portal \
         cpanel ftp autodiscover autoconfig _domainconnect m old new store events; do
  r=$(q @1.1.1.1 "$h.$D" ANY; q @1.1.1.1 "$h.$D" A; q @1.1.1.1 "$h.$D" CNAME; q @1.1.1.1 "$h.$D" TXT)
  [ -n "$r" ] && { echo; echo "## $h.$D"; echo "$r" | sort -u; }
done
echo; echo "## _dmarc.$D TXT"; q @1.1.1.1 "_dmarc.$D" TXT
for s in google default selector1 selector2 k1 s1 s2 mail dkim mandrill mxvault zoho sendgrid smtp; do
  r=$(q @1.1.1.1 "$s._domainkey.$D" TXT; q @1.1.1.1 "$s._domainkey.$D" CNAME)
  [ -n "$r" ] && { echo; echo "## DKIM selector $s"; echo "$r"; }
done
for s in _mta-sts _smtp._tls _github-pages-challenge-ywamsfbayarea _github-challenge-ywamsfbayarea-org; do
  r=$(q @1.1.1.1 "$s.$D" TXT); [ -n "$r" ] && { echo; echo "## $s.$D TXT"; echo "$r"; }
done
echo; echo "## Cross-check with 8.8.8.8 (A, MX, NS)"; q @8.8.8.8 "$D" A; q @8.8.8.8 "$D" MX; q @8.8.8.8 "$D" NS
echo; echo "## DNSSEC signatures (RRSIG records on the SOA; 0 = not signed)"; dig +dnssec @1.1.1.1 "$D" SOA 2>/dev/null | grep -c RRSIG
echo; echo "## WHOIS (registrar, dates, nameservers, status)"
whois "$D" 2>/dev/null | grep -iE '^\s*(registrar|registrar url|creation date|registry expiry date|registrar registration expiration date|updated date|name server|domain status|dnssec)' | sort -u
echo; echo "## TLS certificate ($D:443)"
echo | timeout 20 openssl s_client -connect "$D:443" -servername "$D" 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName 2>/dev/null
for u in "http://$D/" "https://$D/" "http://www.$D/" "https://www.$D/"; do
  echo; echo "## HTTP $u"; curl -sS -o /dev/null -D - --max-time 25 -A 'YWAM-SantaCruz-Migration-Audit/1.0' "$u" | tr -d '\r' | \
    grep -iE '^(HTTP/|location|server|strict-transport|content-security|x-frame|x-content-type|referrer-policy|permissions-policy|cache-control|x-powered-by|cf-|via|x-cache|alt-svc|set-cookie: [^=]+)' | sed -E 's/(set-cookie: [^=]+)=.*/\1=…/I'
done
