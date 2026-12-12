"""Rebuild the filing snapshots from the exact EDGAR HTML files."""

import argparse
import json
import re
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"


class Blocks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks = []
        self.buffer = []

    def handle_data(self, data):
        self.buffer.append(data)

    def handle_endtag(self, tag):
        if tag in ("div", "p", "tr"):
            text = " ".join("".join(self.buffer).split())
            if text:
                self.blocks.append(text)
            self.buffer.clear()


def extract(html: bytes) -> dict:
    parser = Blocks()
    parser.feed(html.decode("utf-8"))
    # Ignore the table of contents, where item numbers stand alone.
    blocks = parser.blocks
    sections = {}
    for item, next_item in (("1", "1A"), ("1A", "1B"), ("7", "7A")):
        start = next(
            i for i, s in enumerate(blocks) if s.upper().startswith(f"ITEM {item}. ")
        )
        end = next(
            i
            for i, s in enumerate(blocks)
            if i > start and s.upper().startswith(f"ITEM {next_item}. ")
        )
        sections[item] = [
            s
            for s in blocks[start:end]
            if 90 < len(s) < 3500
            and re.match("[A-Z]", s)
            and s.endswith(".")
            and "Table of Contents" not in s
        ]
    return sections


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "directory",
        type=Path,
        help="Folder with issuer-year HTML files, e.g. NVDA-2025.html",
    )
    args = parser.parse_args()
    for path in sorted(DATA.glob("*-20??.json")):
        ticker = path.stem
        record = json.loads(path.read_text(encoding="utf-8"))
        raw = (args.directory / f"{ticker}.html").read_bytes()
        if sha256(raw).hexdigest() != record["sha256"]:
            raise ValueError(f"Unexpected filing for {ticker}")
        record.update(extract(raw))
        path.write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
