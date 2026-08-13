"""Generate a QR code PNG pointing to the RSVP form URL."""
import argparse
import sys
from pathlib import Path

import qrcode


def generate(url: str, output: Path) -> None:
    img = qrcode.make(url)
    img.save(str(output))
    print(f"QR code saved to {output}  →  {url}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate RSVP QR code")
    parser.add_argument("url", help="Public URL of the RSVP form (e.g. https://ai-rsvp.up.railway.app/rsvp)")
    parser.add_argument("--output", default="rsvp_qr.png", help="Output file path (default: rsvp_qr.png)")
    args = parser.parse_args()
    generate(args.url, Path(args.output))


if __name__ == "__main__":
    main()
