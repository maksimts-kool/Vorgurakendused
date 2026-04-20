#!/bin/bash
set -euo pipefail

token_file="/run/tokens/kibana_service_token"

response="$(curl -s -u "elastic:${ELASTIC_PASSWORD}" \
  -X POST "http://elasticsearch:9200/_security/service/elastic/kibana/credential/token" \
  -H 'Content-Type: application/json')"

token="$(printf '%s' "$response" | sed -n 's/.*"value":"\([^"]*\)".*/\1/p')"

if [ -z "$token" ]; then
  echo "Kibana service account token was not created." >&2
  echo "$response" >&2
  exit 1
fi

printf '%s' "$token" > "$token_file"
