"""Why 1-3-4-2?  (companion to gubbgub.github.io/engines.html, opening video)

Render:  manim -pqh firing_order.py FiringOrder

An inline-4 seen from the side: four cylinders, each on its own crank throw.
Every frame is computed from ONE number, the crank angle theta (a ValueTracker),
using the same slider-crank formula as section 1 of the article:

    x(a) = R cos a + sqrt(L^2 - R^2 sin^2 a)

Cylinder i is at a point in its 720-degree, four-stroke cycle given by
phi_i = theta - OFFSET[i]. The offsets ARE the firing order: cylinder 1 fires at 0,
cylinder 3 at 180, cylinder 4 at 360, cylinder 2 at 540.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tariffs"))   # shared site_style.py

import numpy as np
from manim import *
from site_style import *

FIRE = "#FF9F0A"    # the power stroke (same orange the site uses in its terminal card)

# LEARN: the firing order lives here and nowhere else. Change it to {1: 0, 2: 180, 3: 360, 4: 540}
# and the pistons stop making sense: 1 and 2 would have to be at the top at different times
# even though the crank shape forces 1 & 4 together and 2 & 3 together.
OFFSET = {1: 0, 3: 180, 4: 360, 2: 540}
ORDER = [1, 3, 4, 2]

R, L = 0.55, 1.7            # crank radius and connecting rod length (scene units)
CRANK_Y = -1.75             # height of the crankshaft centerline
HEAD_Y = 1.15               # cylinder head (top of the combustion chamber)
BORE = 1.5                  # cylinder width
XS = {1: -4.8, 2: -1.6, 3: 1.6, 4: 4.8}

# stroke name, chamber color, chamber opacity. Each stroke is 180 degrees of crank rotation.
STROKES = [
    ("POWER", FIRE, 0.85),
    ("EXHAUST", INK_3, 0.30),
    ("INTAKE", ACCENT, 0.12),
    ("COMPRESSION", ACCENT, 0.42),
]


def label(text, size=24, color=INK, font=SANS, weight=NORMAL):
    return Text(text, font=font, font_size=size, color=color, weight=weight)


def phase(theta, cyl):
    """Where cylinder `cyl` is in its 720-degree cycle (0 = top of the power stroke)."""
    return (theta - OFFSET[cyl]) % 720


def piston_y(alpha_deg):
    """Wrist-pin height from the slider-crank formula. alpha = 0 is top dead center."""
    a = np.radians(alpha_deg)
    return CRANK_Y + R * np.cos(a) + np.sqrt(L**2 - (R * np.sin(a)) ** 2)


def cylinder(theta, cyl):
    x = XS[cyl]
    phi = phase(theta, cyl)
    alpha = phi % 360                       # the crank turns twice per 720-degree cycle
    stroke, color, opacity = STROKES[int(phi // 180)]

    pin = np.array([x + R * np.sin(np.radians(alpha)), CRANK_Y + R * np.cos(np.radians(alpha)), 0])
    wrist = np.array([x, piston_y(alpha), 0])
    top = wrist[1] + 0.32

    # the power stroke starts bright and fades as the gas expands and cools
    if stroke == "POWER":
        opacity = 0.85 - 0.55 * (phi / 180)

    chamber = Polygon([x - BORE / 2, top, 0], [x + BORE / 2, top, 0],
                      [x + BORE / 2, HEAD_Y, 0], [x - BORE / 2, HEAD_Y, 0])
    chamber.set_stroke(width=0).set_fill(color, opacity)

    walls = VGroup(
        Line([x - BORE / 2 - 0.04, HEAD_Y, 0], [x - BORE / 2 - 0.04, -0.9, 0]),
        Line([x + BORE / 2 + 0.04, HEAD_Y, 0], [x + BORE / 2 + 0.04, -0.9, 0]),
        Line([x - BORE / 2 - 0.12, HEAD_Y + 0.04, 0], [x + BORE / 2 + 0.12, HEAD_Y + 0.04, 0]),
    ).set_stroke(INK, 3)

    piston = RoundedRectangle(corner_radius=0.05, width=BORE - 0.06, height=0.5)
    piston.move_to([x, wrist[1] + 0.07, 0]).set_fill(SURFACE, 1).set_stroke(INK, 2.5)

    rod = Line(wrist, pin).set_stroke(INK_2, 6)
    throw = Circle(R).move_to([x, CRANK_Y, 0]).set_stroke(LINE, 2)
    web = Line([x, CRANK_Y, 0], pin).set_stroke(INK_3, 7)
    pins = VGroup(Dot(wrist, 0.06, color=INK), Dot(pin, 0.07, color=INK), Dot([x, CRANK_Y, 0], 0.05, color=INK_3))

    plug = Line([x, HEAD_Y + 0.04, 0], [x, HEAD_Y + 0.28, 0]).set_stroke(INK, 4)
    parts = VGroup(chamber, throw, web, rod, piston, walls, plug, pins)

    if stroke == "POWER" and phi < 30:      # the spark
        k = 1 - phi / 30
        spark = Star(8, outer_radius=0.32 * (0.6 + k), inner_radius=0.12, color=FIRE)
        spark.set_fill(FIRE, 0.9 * k).set_stroke(FIRE, 2, opacity=k).move_to([x, HEAD_Y - 0.15, 0])
        parts.add(spark)

    # labels sit above the cylinder head so the captions at the bottom have room
    st = label(stroke, 15, FIRE if stroke == "POWER" else INK_3, LABEL, weight=BOLD if stroke == "POWER" else NORMAL)
    st.move_to([x, HEAD_Y + 0.62, 0])
    name = label(str(cyl), 30, INK, SERIF).next_to(st, UP, buff=0.1)
    parts.add(name, st)
    return parts


class FiringOrder(Scene):
    def construct(self):
        # ---------- Title ----------
        tag = label("DEEP DIVE · ENGINES", 18, INK_3, LABEL)
        title = label("Why 1-3-4-2?", 60, INK, SERIF)
        sub_t = label("A four-cylinder engine doesn't fire its cylinders in order", 24, INK_2)
        VGroup(tag, title, sub_t).arrange(DOWN, buff=0.3)
        self.play(FadeIn(tag, shift=UP * 0.2), Write(title), run_time=1.4)
        self.play(FadeIn(sub_t, shift=UP * 0.1))
        self.wait(1.2)
        header = label("Why 1-3-4-2?", 30, INK, SERIF).to_corner(UL, buff=0.45)
        self.play(FadeOut(tag), FadeOut(sub_t), ReplacementTransform(title, header))

        # ---------- The engine ----------
        theta = ValueTracker(0)
        engine = always_redraw(lambda: VGroup(*[cylinder(theta.get_value(), c) for c in (1, 2, 3, 4)]))
        shaft = Line([-6.0, CRANK_Y, 0], [6.0, CRANK_Y, 0]).set_stroke(LINE, 4)
        self.play(FadeIn(shaft), FadeIn(engine), run_time=1.2)

        # firing-order ticker: the box of whichever cylinder is on its power stroke lights up
        def ticker():
            th = theta.get_value()
            boxes = VGroup()
            for c in ORDER:
                on = phase(th, c) < 180
                sq = RoundedRectangle(corner_radius=0.08, width=0.62, height=0.62)
                sq.set_stroke(FIRE if on else LINE, 2).set_fill(FIRE if on else SURFACE, 0.9 if on else 1)
                num = label(str(c), 26, SURFACE if on else INK_2, SERIF)
                boxes.add(VGroup(sq, num))
            boxes.arrange(RIGHT, buff=0.16)
            head = label("FIRING ORDER", 15, INK_3, LABEL)
            g = VGroup(head, boxes).arrange(RIGHT, buff=0.3)
            g.to_corner(UR, buff=0.45)
            return g

        def angle_readout():
            th = theta.get_value() % 720
            t = label(f"crank angle {int(th):>3d}°", 16, INK_3, LABEL)
            return t.next_to(header, DOWN, aligned_edge=LEFT, buff=0.15)

        tick = always_redraw(ticker)
        ang = always_redraw(angle_readout)
        self.play(FadeIn(tick), FadeIn(ang))

        caption = [None]

        def say(*rows, wait=0.0):
            txt = VGroup(*[label(r, 23, INK_2) for r in rows]).arrange(DOWN, buff=0.1).to_edge(DOWN, buff=0.3)
            if caption[0] is None:
                self.play(FadeIn(txt, shift=UP * 0.1), run_time=0.6)
            else:
                self.play(FadeOut(caption[0], shift=UP * 0.1), FadeIn(txt, shift=UP * 0.1), run_time=0.6)
            caption[0] = txt
            if wait:
                self.wait(wait)

        def turn(degrees, seconds):
            self.play(theta.animate.increment_value(degrees), run_time=seconds, rate_func=linear)

        # ---------- One full cycle, slowly ----------
        say("Each cylinder: intake, compression, power, exhaust.",
            "One full cycle takes two turns of the crankshaft.")
        turn(720, 11)

        say("Only one stroke in four makes power. The other cylinders",
            "fill the gaps: one fires every 180° of crank rotation.")
        turn(720, 8)

        # ---------- Why not 1-2-3-4? ----------
        def pair_box(cyls, color):
            # a frame around each whole cylinder, from the head down past the crank
            return VGroup(*[RoundedRectangle(corner_radius=0.1, width=BORE + 0.55,
                                             height=(HEAD_Y + 0.35) - (CRANK_Y - R - 0.35))
                            .move_to([XS[c], (HEAD_Y + 0.35 + CRANK_Y - R - 0.35) / 2, 0])
                            .set_stroke(color, 3) for c in cyls])

        b14 = pair_box((1, 4), ACCENT)
        say("The crankshaft's shape locks pistons 1 and 4 together...")
        self.play(FadeIn(b14))
        turn(360, 4.5)
        b23 = pair_box((2, 3), FIRE)
        say("...and pistons 2 and 3, half a turn behind them.")
        self.play(FadeOut(b14), FadeIn(b23))
        turn(360, 4.5)
        self.play(FadeOut(b23))

        say("So after 1 fires, only 2 or 3 is at the top, ready. Hopping across",
            "the block spreads each shove along the crankshaft instead of piling it up.")
        turn(720, 9)

        # ---------- Full speed ----------
        say("At 3,000 rpm that's 100 power strokes every second.",
            "Speed it up and the pattern blurs into what looks random.")
        turn(720 * 6, 5)
        turn(720, 3)
        self.wait(0.4)

        # ---------- End card ----------
        self.play(*[FadeOut(m) for m in (engine, shaft, tick, ang, caption[0], header)], run_time=0.8)
        end = VGroup(
            label("1 → 3 → 4 → 2", 54, INK, SERIF),
            label("Even pulses in time. Spread-out loads in space.", 26, INK_2),
            label("gubbgub.github.io", 18, ACCENT, LABEL),
        ).arrange(DOWN, buff=0.35)
        self.play(FadeIn(end[0], shift=UP * 0.2), run_time=0.8)
        self.play(FadeIn(end[1:], shift=UP * 0.1))
        self.wait(2.2)


class FiringOrderStill(Scene):
    """A single frame for the README and the video poster (cylinder 1 just fired)."""
    def construct(self):
        th = 12
        self.add(Line([-6.0, CRANK_Y, 0], [6.0, CRANK_Y, 0]).set_stroke(LINE, 4))
        self.add(*[cylinder(th, c) for c in (1, 2, 3, 4)])
        self.add(label("Why 1-3-4-2?", 30, INK, SERIF).to_corner(UL, buff=0.45))
