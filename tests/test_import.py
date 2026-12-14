"""Synthetic structure checks only; no user's pet, image or account is accessed."""

from pathlib import Path
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
SLOT = "lilac-dragon"
FRAMES = [6, 8, 8, 4, 5, 8, 6, 6, 6, 8, 8]


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def fixture(rows=9, extra=False):
    """Each used cell has one opaque test pixel, not an illustration."""
    raw = bytearray((1536 * 4 + 1) * 208 * rows)
    for row in range(rows):
        for col in range(FRAMES[row]):
            raw[(row * 208 + 100) * 6145 + 4 * (col * 192 + 91) + 4] = 255
    if extra:
        raw[4 + 7 * 192 * 4] = 255
    header = struct.pack(">IIBBBBB", 1536, rows * 208, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"tEXt", b"Test\x00not copied") + chunk(b"IDAT", zlib.compress(raw))
            + chunk(b"IEND", b""))


class ImportTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="check import ")
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.home = self.base / "app"
        self.home.mkdir()
        self.pets = self.home / "pets"
        self.target = self.pets / SLOT
        self.image = self.base / "atlas file.png"
        self.image.write_bytes(fixture())
        self.env = {**os.environ, "CODEX_HOME": str(self.home),
                    "USERPROFILE": str(self.base), "HOME": str(self.base)}

    def command(self, action, ok=True, path=None):
        args = [sys.executable, "-I", "-B", str(ROOT / "lilac.py"), action]
        if action != "remove" or path is not None:
            args.append(str(path or self.image))
        result = subprocess.run(args, cwd=self.base, env=self.env, capture_output=True,
                                text=True, timeout=20)
        self.assertEqual(result.returncode == 0, ok, (action, result.stdout, result.stderr))

    def test_readonly(self):
        self.command("verify")
        self.command("invalid", False)
        self.assertFalse(self.pets.exists())

    def test_both_sizes_and_metadata(self):
        results = []
        for rows in (9, 11):
            original = fixture(rows)
            self.image.write_bytes(original)
            self.command("install")
            self.assertEqual(self.image.read_bytes(), original)
            installed = (self.target / "spritesheet.png").read_bytes()
            self.assertEqual(struct.unpack(">II", installed[16:24]), (1536, 1872))
            self.assertNotIn(b"not copied", installed)
            results.append(installed)
            self.command("remove")
            self.assertFalse(self.target.exists())
        self.assertEqual(*results)

    def test_default_location(self):
        del self.env["CODEX_HOME"]
        profile = self.base / ".codex"
        profile.mkdir()
        self.command("install")
        self.assertTrue((profile / "pets/lilac-dragon/pet.json").exists())
        self.command("remove")

    def test_corrupt_and_padding(self):
        good = fixture()
        for bad in (good[:-1], good + b"x", good[:48] + b"\0" + good[49:],
                    b"not png", fixture(8), fixture(9, extra=True)):
            self.image.write_bytes(bad)
            self.command("install", False)
            self.assertFalse(self.target.exists())

    def test_no_overwrite(self):
        self.target.mkdir(parents=True)
        note = self.target / "pet.json"
        note.write_bytes(b"other")
        self.command("install", False)
        self.command("remove", False)
        self.assertEqual(note.read_bytes(), b"other")

    def test_neighbors_and_prefs(self):
        sibling = self.pets / "elsewhere"
        sibling.mkdir(parents=True)
        note = sibling / "pet.json"
        pref = self.home / "config.toml"
        for path in (note, pref):
            path.write_bytes(b"untouched")
        self.command("install")
        self.command("install", False)
        self.command("remove")
        self.command("remove")
        for path in (note, pref):
            self.assertEqual(path.read_bytes(), b"untouched")

    def test_changed_files(self):
        self.command("install")
        extra = self.target / "user file"
        extra.write_bytes(b"keep")
        self.command("remove", False)
        self.assertTrue(extra.exists())
        extra.unlink()
        (self.target / "spritesheet.png").write_bytes(b"changed")
        self.command("remove", False)
        self.assertTrue((self.target / "pet.json").exists())
        (self.target / ".lilac-receipt").unlink()
        self.command("remove", False)

    def test_symlink(self):
        other = self.base / "external"
        other.mkdir()
        try:
            self.pets.symlink_to(other, target_is_directory=True)
        except OSError:
            self.skipTest("No permission to create unprivileged symbolic links")
        self.command("install", False)
        self.command("remove", False)
        self.pets.unlink()
        self.pets.mkdir()
        self.target.symlink_to(other, target_is_directory=True)
        self.command("install", False)
        self.command("remove", False)
        self.assertFalse(list(other.iterdir()))

    def test_invalid_home_and_removal_path(self):
        self.command("remove", False, self.image)
        for bad in ("relative", str(self.base / "missing"), str(self.home / ".." / "other")):
            self.env["CODEX_HOME"] = bad
            self.command("install", False)
        self.assertFalse((self.base / "missing").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
