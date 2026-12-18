#!/usr/bin/env python3
"""One-off: shrink heavy PNG screenshots without visible change (256-colour palette, stripped metadata)."""
import pathlib, sys
from PIL import Image

IMG = pathlib.Path(__file__).resolve().parent.parent / "deploy" / "public" / "images"
MIN_BYTES = 150_000
saved = 0
for p in sorted(IMG.glob("*.png")):
    before = p.stat().st_size
    if before < MIN_BYTES:
        continue
    im = Image.open(p)
    im.load()
    mode = "RGBA" if ("A" in im.getbands()) else "RGB"
    q = im.convert(mode).quantize(256, method=Image.Quantize.FASTOCTREE if mode == "RGBA" else Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    tmp = p.with_suffix(".tmp.png")
    q.save(tmp, optimize=True)
    after = tmp.stat().st_size
    if after < before * 0.8:
        tmp.replace(p); saved += before - after
        print("%-45s %7d -> %7d" % (p.name, before, after))
    else:
        tmp.unlink()
print("saved %.1f MB" % (saved / 1e6))
