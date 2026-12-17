"""Static PNG overlays and a per-vertex table for human review of the user's own CT input.

Depth runs downwards in every image. Yellow: straight line between the supplied marks.
Cyan: proposed (exported) surface. Magenta: supplied marks. Green: transverse path.
Red dot: proposed vertex carrying at least one review flag.
"""

import numpy as np
from PIL import Image, ImageDraw

SCALE = 3
YELLOW, CYAN, MAGENTA, GREEN, RED = (255, 220, 0), (0, 220, 255), (255, 0, 220), (0, 230, 80), (255, 30, 30)
FLAGS = (
    "nonpositive_separation",
    "overlapping_8_voxel_depth_bands",
    "disagreement_over_8",
    "aperture_spread_over_4",
    "outside_section",
)


def picture(section):
    """section is (lateral, depth); the result has lateral to the right and depth downwards."""
    grey = np.clip(np.rint(section.T), 0, 255).astype(np.uint8)
    image = Image.fromarray(grey)
    return image.resize((image.width * SCALE, image.height * SCALE), Image.NEAREST).convert("RGB")


def pixel(lateral, depth, half_width):
    return (
        float((lateral + half_width + 0.5) * SCALE),
        float((np.clip(depth, -80, 80) + 80 + 0.5) * SCALE),
    )


def polyline(draw, laterals, depths, half_width, colour, width):
    draw.line([pixel(a, d, half_width) for a, d in zip(laterals, depths)], fill=colour, width=width)


def dot(draw, lateral, depth, half_width, colour, radius):
    x, y = pixel(lateral, depth, half_width)
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=colour)


def write_images(folder, rows, cross, obj, values):
    folder.mkdir()
    u = np.arange(-140, 141, 20)  # 15 along-track positions; the export keeps indices 2..12
    flagged = np.any([values[name] for name in FLAGS], axis=0)
    start, end, check = (np.asarray(obj[k], dtype=float) for k in ("start", "end", "check"))
    for r in range(5):
        base = picture(rows[r, 0])
        base.save(folder / f"row_{r}_raw.png")
        draw = ImageDraw.Draw(base)
        for i in range(3):
            polyline(draw, u, values["straight"][r, :, i], 160, YELLOW, 1)
            polyline(draw, u[2:13], values["local"][r, 2:13, i, 2], 160, CYAN, 2)
            for c in range(2, 13):
                if flagged[r, c]:
                    dot(draw, u[c], values["local"][r, c, i, 2], 160, RED, 3)
            if r in (0, 2, 4):
                for along, marks in ((-160, start), (160, end)):
                    dot(draw, along, marks[r // 2, i], 160, MAGENTA, 4)
        base.save(folder / f"row_{r}_overlay.png")
    base = picture(cross[0])
    base.save(folder / "cross_raw.png")
    draw = ImageDraw.Draw(base)
    across = np.arange(-40, 41, 20)
    for i in range(3):
        polyline(draw, across, values["local"][:, 7, i, 2], 60, CYAN, 2)
        dot(draw, 0, values["landmarks"][i], 60, GREEN, 5)
        dot(draw, -60, check[0, i], 60, MAGENTA, 4)
        dot(draw, 60, check[1, i], 60, MAGENTA, 4)
    base.save(folder / "cross_overlay.png")


def write_table(path, values, xyz):
    """One row per exported vertex. surface 0..2 is supplied depth order, not sheet identity."""
    head = "surface,row,col,x_l0,y_l0,z_l0,straight_depth,proposed_depth,end_disagreement,aperture_spread,flags"
    lines = [head]
    for i in range(3):
        for r in range(5):
            for c in range(11):
                k = c + 2
                numbers = [
                    *xyz[r, c, i],
                    values["straight"][r, k, i],
                    values["local"][r, k, i, 2],
                    values["disagreement"][r, k, i],
                    values["spread"][r, k, i],
                ]
                names = "|".join(name for name in FLAGS if values[name][r, k])
                lines.append(",".join([str(i), str(r), str(c), *(f"{n:.4f}" for n in numbers), names]))
    with path.open("xb") as h:
        h.write(("\n".join(lines) + "\n").encode())
