#!/bin/sh
set -eu

token_file="/run/tokens/kibana_service_token"

while [ ! -s "$token_file" ]; do
  sleep 1
done

export ELASTICSEARCH_SERVICEACCOUNTTOKEN="$(cat "$token_file")"
exec /usr/local/bin/kibana-docker
