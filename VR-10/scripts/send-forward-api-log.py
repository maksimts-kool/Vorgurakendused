#!/usr/bin/env python3
import argparse
import json
import ssl
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Optional


DEFAULT_BASE_URL = "https://srv1073565.hstgr.cloud:8443/api/v1"
DEFAULT_API_ID = "public"
DEFAULT_API_KEY = "public"
DEFAULT_SERVICE = "KalleOlumets"


def build_ssl_context(verify_tls: bool) -> ssl.SSLContext:
    context = ssl.create_default_context()
    if not verify_tls:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


def iso_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def build_message(name: Optional[str], message: Optional[str]) -> str:
    if message:
        return message
    if name:
        return f"Tere, siin {name}"
    raise ValueError("Määra kas --message või --name.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Saada üks logikirje VR 10.4 Logs Forward API /logs otspunkti."
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="API baas-URL")
    parser.add_argument("--api-id", default=DEFAULT_API_ID, help="x-api-id päis")
    parser.add_argument("--api-key", default=DEFAULT_API_KEY, help="x-api-key päis")
    parser.add_argument("--name", default=None, help='Lisab sõnumi kujul "Tere, siin <nimi>"')
    parser.add_argument("--message", default=None, help="Logi sõnum. Kui see on määratud, eelistatakse seda.")
    parser.add_argument("--service", default=DEFAULT_SERVICE, help="service välja väärtus")
    parser.add_argument("--level", default="INFO", help="Logitase, näiteks INFO või DEBUG")
    parser.add_argument(
        "--metadata",
        default="{}",
        help='metadata väljade JSON-string, näiteks \'{"course":"VR-10.4"}\'',
    )
    parser.add_argument("--timestamp", default=None, help="Soovi korral määra ajatempel ise")
    parser.add_argument(
        "--verify-tls",
        action="store_true",
        help="Kontrolli HTTPS sertifikaati. Vaikimisi on kontroll välja lülitatud nagu curl -k.",
    )
    parser.add_argument("--timeout", type=float, default=15.0, help="Päringu timeout sekundites")
    args = parser.parse_args()

    try:
        metadata = json.loads(args.metadata)
    except json.JSONDecodeError as error:
        print(f"--metadata ei olnud korrektne JSON: {error}", file=sys.stderr)
        return 1

    if not isinstance(metadata, dict):
        print("--metadata peab olema JSON-objekt.", file=sys.stderr)
        return 1

    try:
        message = build_message(args.name, args.message)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 1

    payload = {
        "level": args.level,
        "message": message,
        "service": args.service,
        "timestamp": args.timestamp or iso_now(),
        "metadata": metadata,
    }

    url = f"{args.base_url.rstrip('/')}/logs"
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
    )
    request.add_header("x-api-id", args.api_id)
    request.add_header("x-api-key", args.api_key)
    request.add_header("Content-Type", "application/json")

    try:
        with urllib.request.urlopen(
            request,
            timeout=args.timeout,
            context=build_ssl_context(args.verify_tls),
        ) as response:
            response_payload = response.read().decode("utf-8")
            data = json.loads(response_payload)
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        print(f"Logi saatmine ebaõnnestus. HTTP {error.code}", file=sys.stderr)
        if body:
            print(body, file=sys.stderr)
        return 1
    except urllib.error.URLError as error:
        print(f"Serveriga ei saanud ühendust: {error}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as error:
        print(f"Serveri vastus ei olnud korrektne JSON: {error}", file=sys.stderr)
        return 1

    print("Saadetud logi:")
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    print("Serveri vastus:")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
