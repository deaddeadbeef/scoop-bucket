#!/usr/bin/env python3
"""Update bucket/oxidenes.json from deaddeadbeef/OxideNES GitHub Releases."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any

REPO = "deaddeadbeef/OxideNES"
PREFERRED_ZIP = "OxideNES-windows-x64.zip"
FALLBACK_EXE = "oxidenes-windows-x64.exe"
MANIFEST_PATH = Path(__file__).resolve().parent.parent / "bucket" / "oxidenes.json"


def http_get_json(url: str) -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "oxidenes-scoop-bucket-updater",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError(f"Expected JSON object from {url}")
    return data


def compute_sha256_from_url(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "oxidenes-scoop-bucket-updater"})
    hasher = hashlib.sha256()
    with urllib.request.urlopen(req, timeout=120) as resp:
        while chunk := resp.read(1024 * 64):
            hasher.update(chunk)
    return hasher.hexdigest()


def resolve_asset(assets: list[dict[str, Any]]) -> tuple[str, str, bool]:
    by_name = {str(asset.get("name") or ""): asset for asset in assets}
    if PREFERRED_ZIP in by_name:
        asset = by_name[PREFERRED_ZIP]
        is_zip = True
        name = PREFERRED_ZIP
    elif FALLBACK_EXE in by_name:
        asset = by_name[FALLBACK_EXE]
        is_zip = False
        name = FALLBACK_EXE
    else:
        raise RuntimeError(
            f"Neither {PREFERRED_ZIP!r} nor {FALLBACK_EXE!r} found in release assets"
        )

    digest = str(asset.get("digest") or "")
    if digest.startswith("sha256:") and len(digest) == 7 + 64:
        sha256 = digest.removeprefix("sha256:")
    else:
        url = str(asset.get("browser_download_url") or "")
        if not url:
            raise RuntimeError(f"Asset {name} has no browser_download_url")
        sha256 = compute_sha256_from_url(url)

    return name, sha256, is_zip


def render_manifest(version: str, asset_name: str, sha256: str, is_zip: bool) -> str:
    base_url = f"https://github.com/{REPO}/releases/download/v{version}/{asset_name}"
    url = base_url if is_zip else f"{base_url}#/oxidenes.exe"
    autoupdate_url = (
        f"https://github.com/{REPO}/releases/download/v$version/{PREFERRED_ZIP}"
    )

    manifest = {
        "version": version,
        "description": "Cycle-accurate NES-compatible emulator with 1990s CRT simulation",
        "homepage": f"https://github.com/{REPO}",
        "license": {
            "identifier": "MITNC-1.0",
            "url": f"https://github.com/{REPO}/blob/main/LICENSE",
        },
        "architecture": {
            "64bit": {
                "url": url,
                "hash": sha256,
            }
        },
        "bin": "oxidenes.exe",
        "shortcuts": [["oxidenes.exe", "OxideNES"]],
        "checkver": "github",
        "autoupdate": {
            "architecture": {
                "64bit": {
                    "url": autoupdate_url,
                }
            }
        },
    }
    return json.dumps(manifest, indent=2) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", help="Release tag to sync (defaults to latest release)")
    parser.add_argument("--manifest", type=Path, default=MANIFEST_PATH)
    parser.add_argument("--release-json", type=Path, help="Optional local release JSON file")
    args = parser.parse_args()

    if args.release_json:
        release = json.loads(args.release_json.read_text(encoding="utf-8"))
    else:
        api_url = (
            f"https://api.github.com/repos/{REPO}/releases/tags/{args.tag}"
            if args.tag
            else f"https://api.github.com/repos/{REPO}/releases/latest"
        )
        release = http_get_json(api_url)
    if release.get("draft") or release.get("prerelease"):
        print(f"Skipping non-stable release {release.get('tag_name')}", file=sys.stderr)
        return 0

    tag_name = str(release.get("tag_name") or "").strip()
    if not tag_name:
        raise RuntimeError("Missing tag_name in release payload")
    version = tag_name.removeprefix("v")

    assets = release.get("assets")
    if not isinstance(assets, list):
        raise RuntimeError("Missing assets array in release payload")

    asset_name, sha256, is_zip = resolve_asset(assets)
    rendered = render_manifest(version, asset_name, sha256, is_zip)

    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    current = args.manifest.read_text(encoding="utf-8") if args.manifest.is_file() else ""
    if current == rendered:
        print(f"bucket/oxidenes.json is already up to date at {version}")
        return 0

    args.manifest.write_text(rendered, encoding="utf-8")
    print(f"Updated bucket/oxidenes.json to {version} ({asset_name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
