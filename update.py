"""Generate a complete Stable manifest from GitHub release metadata."""
import argparse
import base64
import json
import os
import re
from pathlib import Path
from urllib.request import Request, urlopen

REPO = "Floorp-Projects/Floorp"
MANIFEST = Path(__file__).with_name("sources.json")


def manifest(release):
    tag = release["tag_name"]
    if release["draft"] or release["prerelease"] or not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError(f"Expected a published Stable release, got {tag}")
    sources = {}
    for arch in ("x86_64", "aarch64"):
        name = f"floorp-linux-{arch}.tar.xz"
        asset, = [a for a in release["assets"] if a["name"] == name]
        url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
        digest = asset.get("digest") or ""
        if (asset["state"] != "uploaded" or asset["browser_download_url"] != url
                or not re.fullmatch(r"sha256:[a-f0-9]{64}", digest)):
            raise ValueError(f"Invalid release asset: {name}")
        encoded = base64.b64encode(bytes.fromhex(digest[7:])).decode()
        sources[f"{arch}-linux"] = {"url": url, "hash": f"sha256-{encoded}"}
    return {"version": tag[1:], "sources": sources}


def update(release, path=MANIFEST):
    new = manifest(release)
    if path.exists():
        old = json.loads(path.read_text())
        if old == new:
            return
        if tuple(map(int, new["version"].split("."))) <= tuple(map(int, old["version"].split("."))):
            raise ValueError("Refusing downgrade or changed assets for an existing version")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(new, indent=2) + "\n")
    tmp.replace(path)


def fetch_release(version):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("Expected a version such as 12.21.5")
    tag = f"v{version}"
    url = f"https://api.github.com/repos/{REPO}/releases/tags/{tag}"
    token = os.getenv("FLOORP_RELEASE_TOKEN")
    request = Request(url)
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=60) as response:
        release = json.load(response)
    if release["tag_name"] != tag:
        raise ValueError(f"Expected release {tag}")
    return release


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", help="Stable version without v, e.g. 12.21.5")
    update(fetch_release(parser.parse_args().version))
