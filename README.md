# ascii

A tiny ray tracer in pure Python — zero dependencies — that renders to ANSI
truecolor ASCII art in the terminal and to real PNG images.

## Features

- Ray–sphere and ray–plane intersection
- Lambert diffuse + Blinn-Phong specular lighting
- Soft shadows and reflection bounces up to depth 4
- 2×2 supersampling, gamma correction
- Parallel rendering across all CPU cores (`multiprocessing`)
- Hand-written PNG encoder (stdlib `zlib` only)

## Usage

```bash
# ANSI truecolor ASCII art in the terminal
python3 raytracer.py

# Render a PNG at any resolution (default 2000x2000)
python3 render.py [size] [out.png]
```

## Files

- `raytracer.py` — the ray tracer (scene + ASCII renderer)
- `render.py` — PNG exporter
- `scene_2000.png` — sample 2000×2000 render (4M pixels, 16M rays, ~1.4 min on 5 cores)
