"""Print the underlying measurements and render the two-walker counterexample."""
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from solver import loading

paper = np.full((986, 1160, 3), 255, np.uint8)
ink = (50, 36, 23)
muted = (108, 88, 66)
teal = (110, 102, 2)
plum = (153, 63, 114)
aa = cv.LINE_AA


def text(x, y, label, scale=.56, color=ink, bold=1, middle=False):
    font = cv.FONT_HERSHEY_SIMPLEX
    w = cv.getTextSize(label, font, scale, bold)[0][0] if middle else 0
    cv.putText(paper, label, (x-w//2, y), font, scale, color, bold, aa)


def read(label):
    image = cv.imread(str(root / "environment/assets" / (label+".png")), -1)
    return image[::3, ::2].reshape(4, 44, 11, 32).transpose(0, 2, 1, 3).reshape(44, 44, 32)


def panel(label, y, color):
    step = read(label)
    force, _, sd = loading(step[None])
    phase = (force[0].cumsum()-.5*force[0])/force[0].sum()
    frames = [int(np.argmin(np.abs(phase-t))) for t in (.39, .58, .67, .82)]
    text(38, y+75, label, .72, color, 2)
    text(38, y+103, "left foot", .45, muted)
    for j, v in enumerate([step.max(0), *step[frames]]):
        x = 153+j*113
        # Same monotonic display curve and pixel aspect ratio throughout.
        tile = np.repeat(np.repeat(np.rint(255*np.sqrt(v/255)).astype('uint8'), 6, 0), 4, 1)
        tile = cv.resize(tile, (80, 165), interpolation=cv.INTER_AREA)
        paper[y:y+165, x:x+80] = cv.applyColorMap(tile, cv.COLORMAP_INFERNO)
        code = "peak" if j == 0 else "f"+str(frames[j-1]+1)
        text(x+40, y+186, code, .48, muted, middle=True)
    a, b = 747, 1102
    nodes = np.linspace(.015, .985, 32)
    x = np.rint(a+(b-a)*nodes).astype(int)
    to_y = lambda mm: y+153-int(round(1.6*mm))
    for mm in (0, 40, 80):
        cv.line(paper, (a, to_y(mm)), (b, to_y(mm)), (227, 226, 221), 1)
        text(a-13, to_y(mm)+5, str(mm), .4, muted, middle=True)
    cv.line(paper, (x[18], y+4), (x[18], y+153), (183, 183, 183), 1)
    pts = np.column_stack([x, [to_y(m) for m in sd[0]]])
    cv.polylines(paper, [pts.astype(np.int32)], False, color, 3, aa)
    cv.circle(paper, tuple(pts[18]), 5, color, -1, aa)
    text(b-98, y+18, f"{sd[0, 18]:.1f} mm", .49, color, 1)
    for percent in (0, 58, 100):
        text(a+int(percent*.01*(b-a)), y+184, str(percent)+"%", .43, muted, middle=True)
    frame = step[frames[1]]
    print(label, "share in rows 27-44", round(float(frame[26:].sum()/frame.sum()), 5))
    print(label, "frames", [t+1 for t in frames],
          "sampled phase", phase[frames].round(3), "spread at", round(nodes[18], 4),
          round(float(sd[0, 18]), 2), "mm")


def draw():
    text(35, 43, "When does the heel unload?", .96, ink, 2)
    text(36, 77, "Frame numbers start at 1. Each column shows the frame closest to that fraction of total impulse.", .54, muted)
    for j, name in enumerate(("Peak", "39%", "58%", "67%", "82%")):
        text(193+j*113, 120, name, .55, ink, 1, True)
    text(923, 120, "Pressure spread along the foot (mm)", .55, ink, 1, True)
    for k, name in enumerate(("LA49", "LB42", "LA50", "LB19")):
        panel(name, 137+208*k, teal if k < 2 else plum)
    cv.line(paper, (35, 541), (1124, 541), (218, 216, 211), 1)
    text(35, 974, "Bright pixels carry more pressure within a sheet. The dot marks the smoothed spread at 57.8% of total impulse.", .51, muted)
    assert cv.imwrite(str(root / "authoring" / "heel.png"), paper)


def blind_choice():
    """Independent pixel check of the comparison described by the visual trial."""
    paper[:] = 255
    text(39, 47, "The last two left-foot matches", .95, ink, 2)
    text(40, 88, "Sum of sensor readings per frame, divided by each step's maximum sum.", .6, muted)
    for i, (pair, color) in enumerate([(("LA20", "LB40", "LF54"), teal),
                                       (("LA38", "LB54", "LF18"), plum)]):
        left, right = 70+566*i, 529+566*i
        to_x = lambda k: left+int(round((right-left)*(k-1)/34))
        to_y = lambda f: 525-int(round(300*f))
        text(left, 150, "   /   ".join(pair), .74, color, 2)
        cv.rectangle(paper, (to_x(11), 197), (to_x(20), 525), (244, 242, 237), -1)
        for tick in (0, .25, .50, .75, 1.):
            cv.line(paper, (left, to_y(tick)), (right, to_y(tick)), (221, 221, 221), 1)
            text(left-33, to_y(tick)+5, f"{tick:.2f}", .42, muted, 1, True)
        for tick in (1, 7, 11, 16, 20, 25, 30, 35):
            text(to_x(tick), 551, str(tick), .46, muted, 1, True)
        text((left+right)//2, 578, "Frame", .47, muted, 1, True)
        for k, name in enumerate(pair):
            f = read(name).sum((1, 2)).astype(float)
            f /= f.max()
            peak, trough = int(f.argmax()), 10+int(f[10:20].argmin())
            pen = [color, ink, (140, 133, 115)][k]
            points = np.array([(to_x(t+1), to_y(h)) for t, h in enumerate(f[:35])])
            cv.polylines(paper, [points.astype(np.int32)], False, pen, 3, aa)
            for z in (peak, trough):
                cv.circle(paper, tuple(points[z]), 5, pen, -1, aa)
            y = 641 + 36*k
            cv.line(paper, (left, y-6), (left+28, y-6), pen, 4, aa)
            text(left+42, y, name, .54, pen, 1)
            text(left+130, y, f"peak f{peak+1}     dip {f[trough]:.3f} at f{trough+1}", .52, ink)
            print(name, "peak frame", peak+1, "dip", round(float(f[trough]), 3), "frame", trough+1)
    text(39, 771, "The shaded interval covers frames 11-20. Dots mark the overall peak and the lowest load in that interval.", .53, muted)
    assert cv.imwrite(str(root / "authoring" / "decision.png"), paper[:800])


if __name__ == "__main__":
    draw()
    blind_choice()
