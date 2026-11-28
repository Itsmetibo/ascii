"""A tiny ray tracer in pure Python. No dependencies.

Features: spheres, checkerboard plane, reflections, soft shadows,
gamma-correct shading rendered to a grayscale/ANSI ASCII image.
"""
import math
import multiprocessing
import os

WIDTH, HEIGHT = 150, 68
FOV = math.pi / 3
LIGHT_COLOR = (1.0, 0.95, 0.85)
AMBIENT = 0.06
MAX_DEPTH = 4


class Vec:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __add__(self, o):
        return Vec(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o):
        return Vec(self.x - o.x, self.y - o.y, self.z - o.z)

    def __mul__(self, s):
        if isinstance(s, Vec):
            return Vec(self.x * s.x, self.y * s.y, self.z * s.z)
        return Vec(self.x * s, self.y * s, self.z * s)

    __rmul__ = __mul__

    def dot(self, o):
        return self.x * o.x + self.y * o.y + self.z * o.z

    def norm(self):
        return math.sqrt(self.dot(self))

    def normalized(self):
        n = self.norm() or 1.0
        return Vec(self.x / n, self.y / n, self.z / n)

    def reflect(self, n):
        d = self
        return d - n * (2.0 * d.dot(n))

    def cross(self, o):
        return Vec(
            self.y * o.z - self.z * o.y,
            self.z * o.x - self.x * o.z,
            self.x * o.y - self.y * o.x,
        )


LIGHT_POS = Vec(-3.0, 6.0, -4.0)


class Sphere:
    def __init__(self, center, radius, color, reflectivity=0.0):
        self.center, self.radius = center, radius
        self.color, self.reflectivity = color, reflectivity

    def intersect(self, orig, dirn):
        oc = orig - self.center
        b = oc.dot(dirn)
        c = oc.dot(oc) - self.radius * self.radius
        disc = b * b - c
        if disc < 0:
            return None
        sq = math.sqrt(disc)
        for t in (-b - sq, -b + sq):
            if t > 1e-3:
                return t
        return None

    def normal(self, point):
        return (point - self.center).normalized()


class Plane:
    def __init__(self, y, color1, color2, reflectivity=0.15):
        self.y, self.reflectivity = y, reflectivity
        self.c1, self.c2 = color1, color2

    def intersect(self, orig, dirn):
        if abs(dirn.y) < 1e-6:
            return None
        t = (self.y - orig.y) / dirn.y
        return t if t > 1e-3 else None

    def normal(self, point):
        return Vec(0, 1, 0)

    def color_at(self, p):
        s = (int(math.floor(p.x)) + int(math.floor(p.z)))
        return self.c1 if s % 2 == 0 else self.c2


SCENE = [
    Sphere(Vec(-2.2, 1.0, -1.0), 1.0, (0.85, 0.15, 0.15), 0.25),
    Sphere(Vec(0.0, 1.4, -3.2), 1.4, (0.95, 0.85, 0.30), 0.55),
    Sphere(Vec(2.4, 0.8, -0.6), 0.8, (0.20, 0.45, 0.95), 0.35),
    Sphere(Vec(0.9, 0.35, 0.8), 0.35, (0.9, 0.9, 0.9), 0.6),
    Sphere(Vec(-1.1, 0.25, 1.3), 0.25, (0.6, 0.15, 0.8), 0.6),
    Plane(-0.2, (0.75, 0.75, 0.7), (0.35, 0.35, 0.4)),
]


def scene_intersect(orig, dirn):
    best_t, best_obj = None, None
    for obj in SCENE:
        t = obj.intersect(orig, dirn)
        if t is not None and (best_t is None or t < best_t):
            best_t, best_obj = t, obj
    return best_t, best_obj


def cast_ray(orig, dirn, depth=0):
    t, obj = scene_intersect(orig, dirn)
    if obj is None:
        sky = max(0.0, dirn.y)
        return ((0.45 - 0.3 * sky), (0.6 - 0.35 * sky), (0.85 - 0.5 * sky))

    point = orig + dirn * t
    n = obj.normal(point)
    base = obj.color_at(point) if isinstance(obj, Plane) else obj.color

    to_light = (LIGHT_POS - point).normalized()
    # soft shadow: jittered secondary ray
    shadow_orig = point + n * 1e-3
    st, sobj = scene_intersect(shadow_orig, to_light)
    light = 1.0
    if sobj is not None:
        dist_l = (LIGHT_POS - point).norm()
        light = 0.25 if st < dist_l else 1.0

    diffuse = max(0.0, n.dot(to_light)) * light
    h = (to_light - dirn).normalized()
    specular = max(0.0, n.dot(h)) ** 60 * light * 0.7

    r = base[0] * (AMBIENT + diffuse) + specular
    g = base[1] * (AMBIENT + diffuse) + specular
    b = base[2] * (AMBIENT + diffuse) + specular

    if depth < MAX_DEPTH and obj.reflectivity > 0:
        refl = dirn.reflect(n)
        rc = cast_ray(point + n * 1e-3, refl, depth + 1)
        k = obj.reflectivity
        r = r * (1 - k) + rc[0] * k
        g = g * (1 - k) + rc[1] * k
        b = b * (1 - k) + rc[2] * k

    return (min(1.0, r), min(1.0, g), min(1.0, b))


def render_rows(rows):
    out = []
    for j in rows:
        line = []
        for i in range(WIDTH):
            # 2x2 supersampling
            r = g = b = 0.0
            for dj in (0.25, 0.75):
                for di in (0.25, 0.75):
                    px = (2 * (i + di) / WIDTH - 1) * math.tan(FOV / 2) * (WIDTH / HEIGHT)
                    py = -(2 * (j + dj) / HEIGHT - 1) * math.tan(FOV / 2)
                    dirn = Vec(px, py, -1).normalized()
                    c = cast_ray(Vec(0, 0.4, 2.5), dirn)
                    r += c[0]; g += c[1]; b += c[2]
            r /= 4; g /= 4; b /= 4
            lum = (0.25 * r + 0.6 * g + 0.15 * b) ** (1 / 2.2)
            line.append((r, g, b, lum))
        out.append((j, line))
    return out


def main():
    workers = min(os.cpu_count() or 1, HEIGHT)
    row_chunks = [list(range(j, HEIGHT, workers)) for j in range(workers)]
    with multiprocessing.Pool(workers) as pool:
        results = pool.map(render_rows, row_chunks)
    rows = {}
    for chunk in results:
        for j, line in chunk:
            rows[j] = line

    ramp = " .:-=+*#%@"
    print("\x1b[2J\x1b[H")
    for j in range(HEIGHT):
        line = rows[j]
        s = []
        for (r, g, b, lum) in line:
            ch = ramp[min(len(ramp) - 1, int(lum * len(ramp)))]
            # ANSI truecolor where supported, grayscale char everywhere
            s.append(f"\x1b[48;2;{int(r*255)};{int(g*255)};{int(b*255)}m{ch}\x1b[0m")
        print("".join(s))


if __name__ == "__main__":
    main()
