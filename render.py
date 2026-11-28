"""Render the scene to a PNG at any resolution.

Usage: python3 render.py [size] [out.png]   (default: 2000 scene_2000.png)
"""
import multiprocessing
import struct
import sys
import time
import zlib

import raytracer as rt


def render_png(n, path):
    rt.WIDTH = rt.HEIGHT = n
    t0 = time.time()
    blocks = [list(range(j, n, 5)) for j in range(5)]
    rows = {}
    with multiprocessing.Pool(5) as pool:
        for block, chunk in pool.imap(_run, blocks):
            for j, line in chunk:
                rows[j] = line
    raw = bytearray()
    for j in range(n):
        for (r, g, b, _lum) in rows[j]:
            raw += bytes((int(r * 255), int(g * 255), int(b * 255)))

    def chunk(typ, data):
        return (
            struct.pack(">I", len(data))
            + typ
            + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
        )

    scan = b"".join(
        b"\x00" + bytes(raw[j * n * 3 : (j + 1) * n * 3]) for j in range(n)
    )
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(scan, 6))
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)
    print(f"rendered {n}x{n} in {(time.time() - t0) / 60:.1f} min -> {path}")


def _run(block):
    return block, rt.render_rows(block)


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    out = sys.argv[2] if len(sys.argv) > 2 else f"scene_{size}.png"
    render_png(size, out)
