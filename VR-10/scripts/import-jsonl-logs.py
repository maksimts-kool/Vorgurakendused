#!/usr/bin/env python3
import argparse
import base64
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ensure_timestamp(document: dict) -> dict:
    timestamp = document.get("@timestamp") or document.get("timestamp") or iso_now()
    document["@timestamp"] = timestamp
    document.setdefault("timestamp", timestamp)
    return document


def parse_line(raw_line: str, component: Optional[str], default_level: str) -> dict:
    document = json.loads(raw_line)
    if component and "component" not in document:
        document["component"] = component
    document.setdefault("level", default_level)
    return ensure_timestamp(document)


def send_document(es_url: str, index: str, username: str, password: str, document: dict, insecure: bool) -> None:
    target = f"{es_url.rstrip('/')}/{index}/_doc"
    payload = json.dumps(document).encode("utf-8")
    request = urllib.request.Request(target, data=payload, method="POST")
    token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    request.add_header("Authorization", f"Basic {token}")
    request.add_header("Content-Type", "application/json")

    context = ssl.create_default_context()
    if insecure:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE

    with urllib.request.urlopen(request, context=context) as response:
        if response.status not in (200, 201):
            raise RuntimeError(f"Elasticsearch vastas staatusega {response.status}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Saada JSONL logikirjed Elasticsearchi indeksisse.")
    parser.add_argument("--file", required=True, help="Sisendfail JSONL kujul")
    parser.add_argument("--index", required=True, help="Sihtindeks, nt server-logs")
    parser.add_argument("--es-url", default="http://localhost:9200", help="Elasticsearchi baas-URL")
    parser.add_argument("--username", default="elastic", help="Elasticsearchi kasutajanimi")
    parser.add_argument("--password", default=None, help="Elasticsearchi parool")
    parser.add_argument("--component", default=None, help="Vaikimisi component väli")
    parser.add_argument("--default-level", default="INFO", help="Vaikimisi logitase")
    parser.add_argument("--insecure", action="store_true", help="Luba HTTPS ilma sertifikaati kontrollimata")
    args = parser.parse_args()

    password = args.password or os.environ.get("ELASTIC_PASSWORD")
    if not password:
        print("Viga: määra ELASTIC_PASSWORD või kasuta --password", file=sys.stderr)
        return 1

    sent = 0
    source = Path(args.file)
    if not source.exists():
        print(f"Viga: faili ei leitud: {source}", file=sys.stderr)
        return 1

    line_number = 0
    try:
        with source.open("r", encoding="utf-8") as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                line = raw_line.strip()
                if not line:
                    continue
                document = parse_line(line, args.component, args.default_level)
                send_document(args.es_url, args.index, args.username, password, document, args.insecure)
                sent += 1
    except json.JSONDecodeError as error:
        print(f"Viga JSON real {line_number}: {error}", file=sys.stderr)
        return 1
    except (urllib.error.URLError, RuntimeError) as error:
        print(f"Viga Elasticsearchi saatmisel: {error}", file=sys.stderr)
        return 1

    print(f"Saadetud {sent} logikirjet indeksisse {args.index}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
