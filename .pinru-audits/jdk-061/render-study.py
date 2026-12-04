from pathlib import Path
import numpy as np
from PIL import Image

outputs = Path(__file__).resolve().parents[2] / "origin-project/jdk-061/public/study"
W, H, F = 640, 400, 575
cx, cy = 320, 170
ys, xs = np.mgrid[:H, :W].astype(np.float32)
sun = np.array([-0.49, 0.80, -0.40], dtype=np.float32)
sun /= np.linalg.norm(sun)

# The same scene is ray traced from every member of a three-by-three array.
# Camera convergence is 8 world units. The foreground of the room is about 3.7.
objects = [
    ("box", (-0.12, -1.09, 6.45), (2.55, .12, .87), (121, 131, 136), "slab"),
    ("box", (1.00, -0.76, 5.55), (.77, .47, .66), (129, 136, 127), "stone"),
    ("box", (-0.42, -0.97, 6.16), (.91, .27, .60), (104, 69, 75), "slab"),
    ("box", (-1.06, -0.17, 8.30), (.70, 1.04, .24), (116, 78, 107), "tower"),
    ("box", (1.88, -0.09, 8.95), (.48, 1.18, .42), (122, 103, 138), "tower"),
    ("sphere", (-.35, -.12, 6.05), (.71, .71, .71), (229, 144, 98), "ribs"),
    ("sphere", (1.18, .03, 5.72), (.48, .48, .48), (190, 209, 170), "green"),
    ("sphere", (.19, -.68, 4.46), (.51, .51, .51), (220, 86, 60), "ribs"),
    ("sphere", (-1.46, -.89, 4.17), (.31, .31, .31), (101, 150, 145), "green"),
    ("sphere", (1.62, -.97, 4.32), (.23, .23, .23), (240, 179, 113), "ribs"),
]

# A ring of glazed beads gives the middle and far planes repeated but nonidentical texture.
for t in np.linspace(0, np.pi * 2, 26, endpoint=False):
    objects.append(("sphere", (.31 + .67*np.cos(t), .26 + .67*np.sin(t), 7.05),
                    (.103, .113, .103), (130, 139, 195), "bead"))

def normalize(a):
    return a / np.sqrt(np.sum(a*a, axis=-1, keepdims=True))

def hit(origin, ray, obj):
    kind, center, extent, *_ = obj
    q = origin - np.array(center)
    if kind == "sphere":
        p = q / extent
        d = ray / extent
        a = np.sum(d*d, axis=-1)
        b = np.sum(p*d, axis=-1)
        c = np.sum(p*p, axis=-1) - 1
        disc = b*b - a*c
        u = (-b - np.sqrt(np.maximum(0, disc))) / a
        normal = (q + ray*u[..., None]) / np.square(extent)
        return np.where((disc >= 0) & (u > 1.e-4), u, np.inf), normal
    safe = np.where(np.abs(ray) < 1.e-8, 1.e-8, ray)
    lo = (-np.array(extent) - q) / safe
    hi = (np.array(extent) - q) / safe
    starts = np.minimum(lo, hi)
    near = starts.max(axis=-1)
    far = np.maximum(lo, hi).min(axis=-1)
    axis = starts.argmax(axis=-1)
    norm = -np.sign(ray) * (np.arange(3) == axis[..., None])
    return np.where((near < far) & (near > 1.e-4), near, np.inf), norm

def render(u, v):
    origin = np.array([u*.34, -v*.34, 0.])
    ray = np.stack(((xs-cx)/F - origin[0]/8, -(ys-cy)/F - origin[1]/8, np.ones_like(xs)), axis=-1)
    t_wall = np.full_like(xs, 12.3)
    t_floor = np.divide(-1.22-origin[1], ray[..., 1], out=np.full_like(xs, np.inf, dtype=float), where=ray[..., 1]<-1.e-8)
    floor = t_floor < t_wall
    depth = np.where(floor, t_floor, t_wall)
    normals = np.zeros(ray.shape, np.float32)
    normals[..., 1] = floor
    normals[..., 2] = np.where(floor, 0, -1)
    owned = np.where(floor, -1, -2)
    for i, obj in enumerate(objects):
        hit_t, n = hit(origin, ray, obj)
        front = hit_t < depth
        depth[front], normals[front], owned[front] = hit_t[front], n[front], i
    normals = normalize(normals)
    point = origin + depth[...,None]*ray
    x, y, z = np.moveaxis(point, -1, 0)
    shadow_origin = point + normals * 0.006
    col = np.zeros(ray.shape)
    wall = (owned == -2)
    sunspot = np.exp(-(.24*(x+2.1)**2+.32*(y-1.3)**2))
    wall_units = np.floor(x*.56)*17 + np.floor((y+1.2)*.72)*31
    wall_joint = (np.abs(np.sin(x*.56*np.pi))<.026) | (np.abs(np.sin((y+1.2)*.72*np.pi))<.023)
    tint = 9 * np.sin(wall_units) + 44*sunspot - 6*wall_joint
    col[wall] = (np.array([102, 86, 110]) + tint[...,None])[wall]
    fl = (owned == -1)
    joint = (np.abs(np.sin(x*1.12*np.pi))<.035) | (np.abs(np.sin(z*.89*np.pi))<.040)
    tile = np.floor(x*1.12) + np.floor(z*.89)*23
    col[fl] = (np.array([173, 145, 128]) + (8 * np.sin(tile)-14*joint)[...,None])[fl]
    for i, obj in enumerate(objects):
        _, _, _, color, material = obj
        mask = owned == i
        n = normals[mask]
        xx, yy, zz = point[mask].T
        if material == "ribs":
            a = np.arctan2(n[:,2], n[:,0])
            grooves = (np.cos(21*a + 9*yy) + .35*np.cos(3*a)) * 14
            specks = 4*np.sin(xx*151.)*np.sin(yy*130.)*np.sin(zz*167.)
            col[mask] = np.array(color) + (grooves + specks)[:,None]
        elif material == "green":
            lines = 12*np.sin(17*np.arctan2(n[:,2],n[:,0])) + 4*np.sin(155*xx+13*yy)
            col[mask] = np.array(color) + lines[:,None]
        elif material == "tower":
            col[mask] = np.array(color) + (12*np.sin(37*xx) + 7*np.cos(yy*9.))[:,None]
        else:
            col[mask] = color
    direct = np.maximum(0, np.sum(sun * normals, axis=-1))
    visibility = np.zeros_like(direct)
    for diff in ((-.10,-.02,-.05), (.08,-.04,.04), (0,0,0),(.04,.04,-.05)):
        light = normalize(sun + diff)
        visible = np.ones_like(direct, dtype=bool)
        for obj in objects:
            distance, _ = hit(shadow_origin, light + np.zeros_like(ray), obj)
            visible &= ~np.isfinite(distance)
        visibility += visible / 4
    noise = np.sin(x*1153.2 + y*773.7 + z*93.1)*np.sin(y*535.2 + z*27.2) * 3.2
    ambient = np.where(wall, .79, .82)
    rgb = col*(ambient + .25 * direct*visibility)[...,None] + noise[...,None]
    vignette = 1 - .19*((xs - 312)/W)**2 - .28*((ys - 205)/H)**2
    rgb *= vignette[...,None]
    return np.clip(rgb, 0, 255).astype("uint8")

for iy in range(3):
    for ix in range(3):
        im = Image.fromarray(render(ix-1, iy-1))
        im.save(outputs / f"view-{iy*3+ix}.webp", "WEBP", quality=92, method=6)
        print(f"rendered {ix},{iy}", flush=True)
