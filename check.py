"""Two narrow, offline regression checks. Python 3.10+, plus FFmpeg for the video."""

import argparse
import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal as D
from hashlib import sha256
from itertools import groupby
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
DIGESTS = {
    "order/before.xlsx": "97ca84eabd176a6a58f265fcd81175e556877324eab57f421f28e5650141798b",
    "order/after.xlsx": "069e0764a644e8626e4f773dcef1cbdd0670d540feb6028505e32ec3ef41f0e5",
    "order/replay.json": "beda07f9cc61bbb2b97e40eb56efe3dc04e4b106c64a90583b2ee731fe18cd6c",
    "video/before.mp4": "fd790b2aa5c34e16300ef4c7c5e7b451c625bc165bf88851e3106900833fa01a",
    "video/after.mp4": "089b8bf4fde88ba90d36495963fdb0334bff712f30ecccedc8dff0722a615ff7",
    "video/script.txt": "4b4d48401221d8bd7c90208a62453b2ffd636c8b83f5aeb8f9007608e4d82986",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fixture(name):
    path = ROOT / name
    data = path.read_bytes()
    if path.suffix in (".txt", ".json"):
        data = data.replace(b"\r\n", b"\n")  # Support Windows line endings.
    require(sha256(data).hexdigest() == DIGESTS[name], f"{name} has changed")
    return path


def cells(path):
    """Only read the single worksheet in the known practice files."""
    with ZipFile(path) as book:
        page = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
    entries = page.findall(".//{*}c")
    formulas = {c.get("r"): c.findtext("{*}f") for c in entries if c.find("{*}f") is not None}
    values = {c.get("r"): c.findtext("{*}v") for c in entries if c.find("{*}v") is not None}
    return formulas, values


ROWS = range(12, 17)


def totals(inputs, end_row):
    """Model the two printed ranges, including the blank quantity case."""
    products = {}
    cents = 0
    for row in ROWS:
        q, price = inputs[f"C{row}"], inputs[f"D{row}"]
        products[row] = (q or D(0)) * price
        if q is not None:
            cents += int(q) * int(100 * price)
    total = sum(products[i] for i in range(12, end_row + 1))
    control = D(cents) / 100
    gap = total - control
    status = "Check total" if gap else "Matches"
    if None in inputs.values():
        status = "Missing input"
    return total, control, gap, status


def inspect_order(path, end_row):
    formulas, values = cells(path)
    expected = {
        "C6": f"SUM(E12:E{end_row})",
        "D6": "SUMPRODUCT(C12:C16,D12:D16)",
        "E6": "C6-D6",
        "E7": 'IF(COUNT(C12:D16)<>10,"Missing input",IF(COUNT(E12:E16)<>5,'
              '"Check amounts",IF(ROUND(E6,2)=0,"Matches","Check total")))',
        **{f"E{r}": f"C{r}*D{r}" for r in ROWS},
    }
    require(formulas == expected, f"{path.name}: unexpected formula or range")
    inputs = {f"{c}{r}": D(values[f"{c}{r}"]) for c in "CD" for r in ROWS}
    for r in ROWS:
        amount = inputs[f"C{r}"] * inputs[f"D{r}"]
        require(amount == D(values[f"E{r}"]), f"Unexpected saved amount on row {r}")
    saved = tuple(D(values[c]) for c in ("C6", "D6", "E6")) + (values["E7"],)
    require(saved == totals(inputs, end_row), f"{path.name}: unexpected saved totals")
    return inputs, values, saved


def check_order():
    original, old_values, old = inspect_order(fixture("order/before.xlsx"), 15)
    inputs, new_values, new = inspect_order(fixture("order/after.xlsx"), 16)
    changed = {c for c in old_values.keys() | new_values.keys()
               if old_values.get(c) != new_values.get(c)}
    require(original == inputs and changed == {"C6", "E6", "E7"}, "Unexpected cell changes")
    require(old == (450, 486, -36, "Check total"), "Unexpected starting order")
    require(new == (486, 486, 0, "Matches"), "Unexpected corrected order")
    print("Order: C6 SUM(E12:E15) -> SUM(E12:E16) | $450.00 -> $486.00")

    edits = json.loads(fixture("order/replay.json").read_text("utf-8"))["edits_in_sequence"]
    require(len(edits) == 10, "Expected ten edits")
    for index, (cell, value, *result) in enumerate(edits, 1):
        inputs[cell] = None if value is None else D(value)
        total, control, gap, status = totals(inputs, 16)
        observed = [f"{v:.2f}" for v in (total, control, gap)] + [status]
        require(result == observed, f"Replay {index} disagrees with the recorded result")
        if cell == "C16" and value == "0":
            require(totals(inputs, 15)[0] == total == 450, "Zero-sign control failed")
        print(f"  {index:2}  {cell} = {value or 'blank':>5}  ${total:.2f}  {status}")
    require(inputs == original, "Replay did not restore all inputs")
    print("PASS  10/10 edits matched the recorded results.")


def color(r, g, b):
    if r > 140 and r > 2 * g and r > 2 * b:
        return "R"
    if r < 65 and g > 68 and b > 68:
        return "T"
    return "."


def marks(scanline):
    pixels = zip(scanline[::3], scanline[1::3], scanline[2::3])
    bands = groupby(color(*pixel) for pixel in pixels)
    return "".join(label for label, run in bands
                   if label != "." and sum(1 for _ in run) >= 12)


def check_frames(ffmpeg, clip, expected):
    # The two original 24 fps exports have identical dimensions and timing.
    # Seek to frame 180 and discard the first four frames of the crop.
    width, height = 390, 76
    command = [
        ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
        "-threads", "1", "-filter_threads", "1", "-protocol_whitelist", "file,pipe",
        "-ss", "7.5", "-i", str(clip), "-map", "0:v:0", "-an",
        "-vf", f"crop={width}:{height}:498:940", "-frames:v", "76",
        "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1",
    ]
    data = subprocess.run(command, check=True, stdout=subprocess.PIPE, timeout=45).stdout
    stride = width * 3
    require(len(data) == 76 * height * stride, f"Incomplete crop for {clip.name}")
    for frame in range(184, 256):
        for y in (944, 962, 990, 1011):
            start = ((frame - 180) * height + (y - 940)) * stride
            actual = marks(data[start:start + stride])
            require(actual == expected,
                    f"{clip.name}, frame {frame}, row {y}: saw {actual!r}, expected {expected}")
    print(f"PASS  {clip.name}: {expected} on 4 lines in each of 72 frames")


def check_video(binary):
    first = fixture("video/before.mp4")
    last = fixture("video/after.mp4")
    words = fixture("video/script.txt").read_text("utf-8").split()
    require(words[-6:] == "It really is just that simple.".split(), "Unexpected last sentence")
    counts = (len(words), len(words[:-6]))
    require(counts == (43, 37) and 15 * 150 // 60 == counts[1], "Unexpected word count")
    print("At 150 wpm: " + " -> ".join(f"{n} words ({n * 60 / 150:.1f}s)" for n in counts))
    ffmpeg = shutil.which(binary)
    require(ffmpeg, "FFmpeg missing. Use --ffmpeg PATH, or run just: python check.py order")
    check_frames(ffmpeg, first, "TTRRRRRR")
    check_frames(ffmpeg, last, "RRRRRR")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", choices=("order", "video", "all"), nargs="?", default="all")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="Path to a trusted FFmpeg executable")
    args = parser.parse_args()
    try:
        if args.part in ("all", "order"):
            check_order()
        if args.part in ("all", "video"):
            check_video(args.ffmpeg)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"FAIL  {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
