#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 4 ]; then
  echo "Kasutus: bash scripts/send-single-log.sh <index> <component> <level> <message>" >&2
  exit 1
fi

index="$1"
component="$2"
level="$3"
shift 3
message="$*"

es_url="${ES_URL:-http://localhost:9200}"
elastic_password="${ELASTIC_PASSWORD:?Määra enne ELASTIC_PASSWORD keskkonnamuutuja}"
timestamp="$(date -u +"%Y-%m-%dT%H:%M:%SZ")"

escaped_message="${message//\\/\\\\}"
escaped_message="${escaped_message//\"/\\\"}"
escaped_component="${component//\\/\\\\}"
escaped_component="${escaped_component//\"/\\\"}"
escaped_level="${level//\\/\\\\}"
escaped_level="${escaped_level//\"/\\\"}"

curl -sS -u "elastic:${elastic_password}" \
  -X POST "${es_url}/${index}/_doc" \
  -H 'Content-Type: application/json' \
  -d "{\"@timestamp\":\"${timestamp}\",\"timestamp\":\"${timestamp}\",\"component\":\"${escaped_component}\",\"level\":\"${escaped_level}\",\"message\":\"${escaped_message}\"}"

echo
