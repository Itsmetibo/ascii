import multiprocessing
import sys
import time

import raytracer as rt

N = int(sys.argv[1])
OUT = sys.argv[2]
BLOCK = 250
ramp = "$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\\|()1{}[]?-_+~<>i!lI;:,\"^`'. "
rt.WIDTH = rt.HEIGHT = N

t0 = time.time()


def run(block):
    return block, rt.render_rows(block)


blocks = [list(range(j, min(j + BLOCK, N))) for j in range(0, N, BLOCK)]
with open(OUT, "w") as f, multiprocessing.Pool(5) as p:
    for done, (block, chunk) in enumerate(p.imap(run, blocks), 1):
        rows = dict(chunk)
        for j in block:
            f.write(
                "".join(
                    ramp[min(len(ramp) - 1, int((1 - l) * len(ramp)))]
                    for (_, _, _, l) in rows[j]
                )
                + "\n"
            )
        f.flush()
        print(f"{done}/{len(blocks)} blocks, {time.time()-t0:.0f}s", flush=True)
print(f"DONE {N}x{N} in {(time.time()-t0)/60:.1f} min", flush=True)
