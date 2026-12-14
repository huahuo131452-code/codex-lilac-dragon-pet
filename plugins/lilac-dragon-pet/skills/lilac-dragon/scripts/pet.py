"""Offline setup for your own desktop sprite atlas. Python 3.9+; no packages needed."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import struct
import sys
import zlib

SLUG = "lilac-dragon"
PNG = b"\x89PNG\r\n\x1a\n"
W, H, EXTENDED = 1536, 1872, 2288
STRIDE = W * 4 + 1
LIMIT = 20 * 1024 * 1024
FRAMES = (6, 8, 8, 4, 5, 8, 6, 6, 6)
NAMES = ("spritesheet.png", ".lilac-receipt", "pet.json")
META = (json.dumps({
    "id": SLUG, "displayName": "Lilac Dragon",
    "description": "A local companion imported from your own sprite atlas.",
    "spritesheetPath": NAMES[0],
}, indent=2) + "\n").encode("ascii")


class Conflict(Exception):
    """A safety check failed; leave the destination alone."""


def inspect_path(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise Conflict(f"Link or reparse point at {path.name}; no changes made.")
    return info


def require_directory(path):
    info = inspect_path(path)
    if info is None or not stat.S_ISDIR(info.st_mode):
        raise Conflict(f"Expected a real directory at {path.name}.")
    return info


def read_local(path, *, installed=False):
    if str(path.absolute()).startswith(("//", "\\\\")):
        raise Conflict("Choose a local file, not a network share.")
    info = inspect_path(path)
    if (not info or not stat.S_ISREG(info.st_mode) or info.st_size > LIMIT
            or (installed and info.st_nlink != 1)):
        raise Conflict(f"Missing, oversized or unsafe file: {path.name}.")
    with path.open("rb") as src:
        if not os.path.samestat(info, os.fstat(src.fileno())):
            raise Conflict("The input file changed. Please retry.")
        data = src.read(LIMIT + 1)
    if len(data) != info.st_size:
        raise Conflict("The input file changed during validation.")
    return data


def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))


def check_alpha(scan):
    """Read only the alpha channel of PNG-filtered rows to validate the cell layout."""
    prev = bytearray(W)
    present = [False] * 8
    for y in range(H):
        pos = STRIDE * y
        kind = scan[pos]
        alpha = bytearray(scan[pos + 4:pos + STRIDE:4])
        if kind == 1:
            for x in range(1, W):
                alpha[x] = (alpha[x] + alpha[x - 1]) & 255
        elif kind == 2:
            for x in range(W):
                alpha[x] = (alpha[x] + prev[x]) & 255
        elif kind in (3, 4):
            a = corner = 0
            for x, up in enumerate(prev):
                if kind == 3:
                    pred = (a + up) // 2
                else:
                    p = a + up - corner
                    da, db, dc = abs(p - a), abs(p - up), abs(p - corner)
                    pred = a if da <= db and da <= dc else up if db <= dc else corner
                a = alpha[x] = (alpha[x] + pred) & 255
                corner = up
        prev = alpha
        for col in range(8):
            if not present[col]:
                present[col] = any(alpha[col * 192:(col + 1) * 192])
        if y % 208 == 207:
            row = y // 208
            if present != [col < FRAMES[row] for col in range(8)]:
                raise Conflict(f"Unexpected frame or padding in row {row + 1}.")
            present = [False] * 8


def pack(raw):
    """Preserve every filtered scanline for the nine desktop states, without resampling."""
    if not raw.startswith(PNG):
        raise Conflict("Choose a PNG sprite atlas, not a reference picture or preview.")
    pos, head, data, ended = 8, None, bytearray(), False
    parts = 0
    while pos + 12 <= len(raw):
        parts += 1
        size, tag = struct.unpack_from(">I4s", raw, pos)
        end = pos + 8 + size
        if parts > 4096 or end + 4 > len(raw):
            raise Conflict("Invalid PNG structure.")
        if zlib.crc32(raw[pos + 4:end]) != struct.unpack_from(">I", raw, end)[0]:
            raise Conflict("PNG integrity check failed.")
        body = raw[pos + 8:end]
        pos = end + 4
        if tag == b"IHDR" and parts == 1 and size == 13:
            head = body
        elif head is None:
            raise Conflict("Invalid PNG header.")
        elif tag == b"IDAT" and not ended:
            data.extend(body)
        elif tag == b"IEND" and not size and pos == len(raw):
            break
        elif tag in (b"acTL", b"fdAT", b"fcTL", b"tRNS") or not tag[0] & 32:
            raise Conflict("Please use a static RGBA PNG, not an animation or indexed image.")
        elif data:
            ended = True
    else:
        raise Conflict("Incomplete PNG file.")
    w, h = struct.unpack(">II", head[:8])
    if w != W or h not in (H, EXTENDED) or head[8:] != bytes([8, 6, 0, 0, 0]):
        raise Conflict("Expected 1536 x 1872 or 1536 x 2288, 8-bit RGBA, non-interlaced PNG.")
    decoder = zlib.decompressobj()
    scan = decoder.decompress(data, STRIDE * h + 1)
    if (len(scan) != STRIDE * h or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or any(kind > 4 for kind in scan[::STRIDE])):
        raise Conflict("Invalid or oversized PNG data.")
    check_alpha(scan)
    # Filter predictors refer only to earlier scanlines. Dropping trailing look
    # rows does not change the bytes of any of the nine state rows.
    header = struct.pack(">II", W, H) + head[8:]
    packed = chunk(b"IDAT", zlib.compress(scan[:STRIDE * H], 6))
    return PNG + chunk(b"IHDR", header) + packed + chunk(b"IEND", b"")


def files_for(image):
    receipt = b"lilac-dragon/v1\n" + hashlib.sha256(image).hexdigest().encode("ascii") + b"\n"
    return dict(zip(NAMES, (image, receipt, META)))


def checked_install(folder):
    require_directory(folder)
    if {child.name for child in folder.iterdir()} != set(NAMES):
        raise Conflict("Unexpected, missing or extra files. Inspect this folder manually.")
    files = {n: read_local(folder / n, installed=True) for n in NAMES}
    if files != files_for(files[NAMES[0]]):
        raise Conflict("The local files differ from this installation's receipt. Stopped.")
    return files


def location(creating):
    raw = os.environ.get("CODEX_HOME")
    home = Path(raw) if raw else Path.home() / ".codex"
    if (not home.is_absolute() or ".." in home.parts or home == home.parent
            or str(home).startswith(("//", "\\\\"))):
        raise Conflict("Use an existing local Codex home with an absolute path.")
    if inspect_path(home) is None:
        raise Conflict("Codex home not found. Open the desktop app first.")
    require_directory(home)
    pets = home / "pets"
    if creating and inspect_path(pets) is None:
        pets.mkdir(mode=0o700)
    if inspect_path(pets) is None:
        return None
    require_directory(pets)
    return pets / SLUG


def same_directory(target, original):
    require_directory(target.parent)
    if not os.path.samestat(original, require_directory(target)):
        raise Conflict("Destination changed during the operation. Stopped.")


def install(content):
    target = location(True)
    if inspect_path(target) is not None:
        raise Conflict("pets/lilac-dragon already exists. Nothing was overwritten.")
    target.mkdir(mode=0o700)
    original = require_directory(target)
    owned = {}
    try:
        # Write the image first so the app never discovers an incomplete sheet.
        for name, data in content.items():
            same_directory(target, original)
            with (target / name).open("xb") as stream:
                owned[name] = os.fstat(stream.fileno())
                stream.write(data)
        same_directory(target, original)
        if checked_install(target) != content:
            raise Conflict("File verification failed.")
    except BaseException:
        # Never recurse or remove a pre-existing file, even on interrupted setup.
        for name, created in reversed(list(owned.items())):
            same_directory(target, original)
            file = target / name
            info = inspect_path(file)
            if info and os.path.samestat(created, info):
                file.unlink()
        same_directory(target, original)
        if not any(target.iterdir()):
            target.rmdir()
        raise
    print("Installed pets/lilac-dragon. Restart the app if needed; select Lilac Dragon in Settings > Pets.")


def remove():
    target = location(False)
    if target is None or inspect_path(target) is None:
        print("Lilac Dragon is not installed. Nothing changed.")
        return
    original = require_directory(target)
    expected = checked_install(target)
    for name in reversed(NAMES):
        same_directory(target, original)
        file = target / name
        info = inspect_path(file)
        if (not info or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or read_local(file, installed=True) != expected[name]):
            raise Conflict("A file changed during removal. Stopped.")
        file.unlink()
    same_directory(target, original)
    target.rmdir()
    print("Removed only pets/lilac-dragon. Your other pets and app settings are unchanged.")


def choose_png():
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError:
        raise Conflict("Add the local PNG path after the action; no file picker is available.")
    try:
        root = tk.Tk()
        root.withdraw()
        name = filedialog.askopenfilename(parent=root, title="Choose your sprite atlas",
                                          filetypes=[("PNG sprite atlas", "*.png")])
        root.destroy()
    except tk.TclError:
        raise Conflict("Add a local PNG path after the action, or use a desktop file picker.")
    if not name:
        raise Conflict("No PNG selected. Nothing changed.")
    return Path(name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("verify", "install", "remove"))
    cli.add_argument("image", type=Path, nargs="?", help="local PNG; choose in a dialog if omitted")
    args = cli.parse_args()
    if args.action == "remove":
        if args.image is not None:
            cli.error("Removal takes no path. It only targets pets/lilac-dragon.")
        remove()
        return
    image = args.image if args.image is not None else choose_png()
    content = files_for(pack(read_local(image)))
    if args.action == "verify":
        print("Validated 9 desktop states, 57 occupied cells, 15 empty cells. Nothing installed.")
    else:
        install(content)


if __name__ == "__main__":
    try:
        main()
    except (Conflict, OSError, ValueError, struct.error, zlib.error) as problem:
        sys.exit(f"Lilac Dragon: {problem}")
