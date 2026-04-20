#!/usr/bin/env python3
import argparse
import json
import ssl
import sys
import urllib.error
import urllib.request


DEFAULT_BASE_URL = "https://srv1073565.hstgr.cloud:8443/api/v1"
DEFAULT_API_ID = "public"
DEFAULT_API_KEY = "public"


def build_ssl_context(verify_tls: bool) -> ssl.SSLContext:
    context = ssl.create_default_context()
    if not verify_tls:
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
    return context


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Kontrolli, kas VR 10.4 Logs Forward API /health otspunkt vastab."
    )
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="API baas-URL")
    parser.add_argument("--api-id", default=DEFAULT_API_ID, help="x-api-id päis")
    parser.add_argument("--api-key", default=DEFAULT_API_KEY, help="x-api-key päis")
    parser.add_argument(
        "--verify-tls",
        action="store_true",
        help="Kontrolli HTTPS sertifikaati. Vaikimisi on kontroll välja lülitatud nagu curl -k.",
    )
    parser.add_argument("--timeout", type=float, default=15.0, help="Päringu timeout sekundites")
    args = parser.parse_args()

    url = f"{args.base_url.rstrip('/')}/health"
    request = urllib.request.Request(url, method="GET")
    request.add_header("x-api-id", args.api_id)
    request.add_header("x-api-key", args.api_key)

    try:
        with urllib.request.urlopen(
            request,
            timeout=args.timeout,
            context=build_ssl_context(args.verify_tls),
        ) as response:
            payload = response.read().decode("utf-8")
            data = json.loads(payload)
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", errors="replace")
        print(f"Healthcheck ebaõnnestus. HTTP {error.code}", file=sys.stderr)
        if body:
            print(body, file=sys.stderr)
        return 1
    except urllib.error.URLError as error:
        print(f"Serveriga ei saanud ühendust: {error}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as error:
        print(f"Serveri vastus ei olnud korrektne JSON: {error}", file=sys.stderr)
        return 1

    print("Healthcheck vastus:")
    print(json.dumps(data, indent=2, ensure_ascii=False))

    if data.get("status") == "ok" and data.get("elasticsearch") == "connected":
        print("Tervisekontroll õnnestus.")
        return 0

    print("Tervisekontroll vastas ootamatu sisuga.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
