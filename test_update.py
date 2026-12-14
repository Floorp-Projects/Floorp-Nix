import json
import tempfile
import unittest
from pathlib import Path

from unittest.mock import patch

from update import REPO, fetch_release, update


def release(version="12.10.0"):
    tag = f"v{version}"
    assets = []
    for arch in ("x86_64", "aarch64"):
        name = f"floorp-linux-{arch}.tar.xz"
        assets.append({
            "name": name,
            "browser_download_url": f"https://github.com/{REPO}/releases/download/{tag}/{name}",
            "state": "uploaded",
            "digest": "sha256:" + "00" * 32,
        })
    return dict(tag_name=tag, draft=False, prerelease=False, assets=assets)


class TestUpdate(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "sources.json"
        update(release("12.9.0"), self.path)

    @patch.dict("os.environ", {"FLOORP_RELEASE_TOKEN": "test-token"})
    @patch("update.urlopen")
    def test_exact_release(self, request):
        with self.assertRaises(ValueError):
            fetch_release("latest")
        request.assert_not_called()
        response = request.return_value.__enter__.return_value
        response.read.return_value = json.dumps(release())
        self.assertEqual(fetch_release("12.10.0"), release())
        request.assert_called_once()
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, f"https://api.github.com/repos/{REPO}/releases/tags/v12.10.0")
        self.assertEqual(sent.get_header("Authorization"), "Bearer test-token")
        self.assertNotIn("Authorization", sent.headers)
        with self.assertRaises(ValueError):
            fetch_release("12.11.0")

    def test_update_and_repeat(self):
        update(release(), self.path)
        result = json.loads(self.path.read_text())
        self.assertEqual(result["version"], "12.10.0")
        self.assertEqual(set(result["sources"]), {"aarch64-linux", "x86_64-linux"})
        for source in result["sources"].values():
            self.assertEqual(source["hash"], "sha256-" + "A" * 43 + "=")
        inode = self.path.stat().st_ino
        update(release(), self.path)
        self.assertEqual(inode, self.path.stat().st_ino)

    def test_invalid_release_preserves_manifest(self):
        previous = self.path.read_bytes()
        assets = release()["assets"]
        for candidate in [
            release("12.8.0"), release("12.10.0-beta"),
            release() | {"draft": True}, release() | {"prerelease": True},
            release() | {"assets": assets[:1]}, release() | {"assets": assets * 2},
        ]:
            with self.assertRaises(ValueError):
                update(candidate, self.path)
            self.assertEqual(previous, self.path.read_bytes())

    def test_invalid_and_replaced_assets(self):
        for version, change in [
            ("12.10.0", {"digest": None}),
            ("12.10.0", {"browser_download_url": "https://example.org"}),
            ("12.10.0", {"state": "starter"}),
            ("12.9.0", {"digest": "sha256:" + "ff" * 32}),
        ]:
            candidate = release(version)
            candidate["assets"][1].update(change)
            with self.assertRaises(ValueError):
                update(candidate, self.path)
