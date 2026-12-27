"""WheelTrace — ikki g‘ildirakli robotning yo‘lini SVG shaklida chizish.

python wheeltrace.py --demo
python wheeltrace.py ticks.csv --diameter 65 --track 150 --ticks 360 -o route.svg
python wheeltrace.py --test

CSV sarlavhasi: left,right
Har satrda chap va o‘ng enkoder impulslarining bir qadamdagi o‘zgarishi
beriladi. Orqaga harakat manfiy. O‘lchamlar millimetrda, burilish chapga musbat.
"""

import argparse
import csv
import math
from pathlib import Path


def trace(steps, diameter, track, ticks):
    scale = math.pi * diameter / ticks
    x = y = heading = 0.0
    path = [(x, y)]
    for left, right in steps:
        distance = (left + right) * scale / 2
        turn = (right - left) * scale / track
        # Sample arcs at intervals of at most five degrees.
        count = max(1, math.ceil(abs(turn) / math.radians(5)))
        half = turn / (2 * count)
        chord = distance / count * (math.sin(half) / half if half else 1)
        for _ in range(count):
            x += chord * math.cos(heading + half)
            y += chord * math.sin(heading + half)
            heading += 2 * half
            path.append((x, y))
    return path, math.degrees(heading)


def read_steps(file):
    with file.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        if next(rows, []) != ["left", "right"]:
            raise ValueError("CSV sarlavhasi left,right bo‘lishi kerak.")
        steps = []
        for row in rows:
            if not row:
                continue
            if len(row) != 2:
                raise ValueError(f"{rows.line_num}-satrda ikkita son kerak.")
            steps.append((int(row[0]), int(row[1])))
        if not steps:
            raise ValueError("Impulslar topilmadi.")
        return steps


def draw(path):
    xs, ys = zip(*path)
    width, height = max(xs) - min(xs), max(ys) - min(ys)
    scale = min(700 / max(width, 1), 380 / max(height, 1))
    pts = [(400 + (x - min(xs) - width / 2) * scale,
            240 - (y - min(ys) - height / 2) * scale) for x, y in path]
    points = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 480">
  <title>WheelTrace: robot yo‘li</title>
  <rect width="800" height="480" fill="#102739"/>
  <polyline points="{points}" stroke="#64e8cd" stroke-width="4" fill="none"/>
  <circle cx="{pts[0][0]}" cy="{pts[0][1]}" r="10" fill="#fff"/>
  <circle cx="{pts[-1][0]}" cy="{pts[-1][1]}" r="6" fill="#ffa64f"/>
</svg>"""


def test():
    path, angle = trace([(360, 360)], 65, 150, 360)
    assert math.isclose(path[-1][0], 65 * math.pi) and angle == 0
    path, angle = trace([(-90, 90)], 100, 100, 360)
    assert path[-1] == (0, 0) and math.isclose(angle, 90)
    path, angle = trace([(0, 180)], 100, 100, 360)
    assert all(math.isclose(v, 50) for v in path[-1])
    assert "<polyline" in draw(path)
    print("OK")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--diameter", type=float, default=65, help="G‘ildirak diametri (mm)")
    parser.add_argument("--track", type=float, default=150, help="G‘ildiraklar oralig‘i (mm)")
    parser.add_argument("--ticks", type=int, default=360, help="Bir aylanishdagi impulslar")
    parser.add_argument("-o", "--output", type=Path, default=Path("path.svg"))
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    if args.test:
        return test()
    if bool(args.file) == args.demo:
        parser.error("CSV fayl yoki --demo tanlang.")
    if not all(math.isfinite(v) and v > 0 for v in (args.diameter, args.track, args.ticks)):
        parser.error("Barcha parametrlar musbat bo‘lishi kerak.")
    if args.output.suffix.lower() != ".svg":
        parser.error("Natija fayli .svg bilan tugashi kerak.")
    try:
        steps = [(720, 720), (0, 416), (540, 540), (416, 0), (360, 360)] if args.demo else read_steps(args.file)
        path, angle = trace(steps, args.diameter, args.track, args.ticks)
        with args.output.open("x", encoding="utf-8") as out:
            out.write(draw(path))
    except FileExistsError:
        parser.error("Fayl mavjud. -o bilan boshqa nom tanlang.")
    except (OSError, ValueError, csv.Error, OverflowError) as error:
        parser.error(str(error))
    x, y = path[-1]
    print(f"x={x:.1f} mm, y={y:.1f} mm, burilish={angle:.1f}° → {args.output}")


if __name__ == "__main__":
    main()
