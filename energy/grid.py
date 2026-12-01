"""Why storms knock out the power  (companion to gubbgub.github.io/plugged-in.html, section 3)

Render:  manim -pqh grid.py Grid

A toy power grid, not a map. It shows three ideas from the article:
  1. N-1: the grid is planned to survive any ONE failure, because power reroutes.
  2. A hurricane breaks many parts at once, mostly last-mile lines with no backup path.
  3. Hardening (burying lines, adding second paths) shrinks how many homes go dark.
The closing numbers are real: EIA Electric Power Annual, Table 11.4 (Florida SAIDI).
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "tariffs"))   # shared site_style.py

import numpy as np
from manim import *
from site_style import *

BREAK = "#C8372D"   # a muted red, used only for things that break


def label(text, size=24, color=INK, font=SANS, weight=NORMAL):
    return Text(text, font=font, font_size=size, color=color, weight=weight)


# ---------- The grid ----------
# LEARN: a grid is a graph. Nodes are plants, substations and neighborhoods; edges are lines.
NODES = {
    "P1": ((-5.6, 1.4), "plant"), "P2": ((-5.6, -1.4), "plant"),
    "S1": ((-2.6, 1.6), "sub"), "S2": ((-2.6, -1.6), "sub"),
    "S3": ((0.9, 1.5), "sub"), "S4": ((0.9, -1.5), "sub"),
    "H1": ((4.6, 2.35), "home"), "H2": ((4.6, 1.5), "home"), "H3": ((4.6, 0.65), "home"),
    "H4": ((4.6, -0.65), "home"), "H5": ((4.6, -1.5), "home"), "H6": ((4.6, -2.35), "home"),
}
# (from, to): drawn from the side power usually comes from
TRANS = [("P1", "S1"), ("P2", "S2"), ("S1", "S2"), ("S1", "S3"), ("S2", "S4"), ("S4", "S3"), ("S1", "S4")]
FEEDS = [("S3", "H1"), ("S3", "H2"), ("S3", "H3"), ("S4", "H4"), ("S4", "H5"), ("S4", "H6")]
EDGES = TRANS + FEEDS


def pos(n):
    x, y = NODES[n][0]
    return np.array([x, y, 0])


def house():
    body = Square(0.34).set_stroke(INK_3, 2)
    roof = Polygon([-0.23, 0.17, 0], [0.23, 0.17, 0], [0, 0.4, 0]).set_stroke(INK_3, 2)
    g = VGroup(body, roof)
    g.set_fill(SURFACE, 1)
    return g


def plant():
    box = RoundedRectangle(corner_radius=0.06, width=0.7, height=0.5).set_stroke(INK_3, 2)
    stack = Rectangle(width=0.14, height=0.32).set_stroke(INK_3, 2).next_to(box, UP, buff=0).shift(RIGHT * 0.18)
    g = VGroup(box, stack)
    g.set_fill(SURFACE, 1)
    return g


def sub():
    return Circle(0.2).set_stroke(INK_3, 2).set_fill(SURFACE, 1)


def energized(dead_edges, dead_nodes, extra_edges=()):
    """Breadth-first search from every working plant over the working lines."""
    edges = [e for e in list(EDGES) + list(extra_edges) if e not in dead_edges]
    live = {n for n, (_, k) in NODES.items() if k == "plant" and n not in dead_nodes}
    frontier = list(live)
    while frontier:
        n = frontier.pop()
        for a, b in edges:
            for u, v in ((a, b), (b, a)):
                if u == n and v not in live and v not in dead_nodes:
                    live.add(v)
                    frontier.append(v)
    return live


class Grid(Scene):
    def construct(self):
        # ---------- Title ----------
        tag = label("DEEP DIVE · ENERGY", 18, INK_3, LABEL)
        title = label("Why storms knock out the power", 52, INK, SERIF)
        sub_t = label("How a grid survives one failure, and why hurricanes break the rule", 24, INK_2)
        VGroup(tag, title, sub_t).arrange(DOWN, buff=0.3)
        self.play(FadeIn(tag, shift=UP * 0.2), Write(title), run_time=1.5)
        self.play(FadeIn(sub_t, shift=UP * 0.1))
        self.wait(1.4)
        header = label("Why storms knock out the power", 28, INK, SERIF).to_corner(UL, buff=0.45)
        self.play(FadeOut(tag), FadeOut(sub_t), ReplacementTransform(title, header))

        # ---------- Build the grid ----------
        nodes = {}
        for n, (_, kind) in NODES.items():
            m = {"plant": plant, "sub": sub, "home": house}[kind]()
            m.move_to(pos(n))
            nodes[n] = m
        lines = {}
        for a, b in EDGES:
            ln = Line(pos(a), pos(b), buff=0.28 if NODES[b][1] != "home" else 0.25)
            ln.set_stroke(INK_3, 3, opacity=0.7)
            lines[(a, b)] = ln

        cols = VGroup(
            label("POWER PLANTS", 16, INK_3, LABEL).move_to([-5.6, 2.55, 0]),
            label("SUBSTATIONS", 16, INK_3, LABEL).move_to([-0.85, 2.55, 0]),
            label("NEIGHBORHOODS", 16, INK_3, LABEL).move_to([4.6, 2.95, 0]),
        )
        self.play(LaggedStart(*[FadeIn(nodes[n], scale=0.8) for n in NODES], lag_ratio=0.05),
                  FadeIn(cols), run_time=1.6)
        self.play(LaggedStart(*[Create(lines[e]) for e in EDGES], lag_ratio=0.06), run_time=1.6)

        caption = [None]

        def say(*rows, wait=0.0):
            txt = VGroup(*[label(r, 24, INK_2) for r in rows]).arrange(DOWN, buff=0.12).to_edge(DOWN, buff=0.35)
            if caption[0] is None:
                self.play(FadeIn(txt, shift=UP * 0.1))
            else:
                self.play(FadeOut(caption[0], shift=UP * 0.1), FadeIn(txt, shift=UP * 0.1))
            caption[0] = txt
            if wait:
                self.wait(wait)

        # dead_edges/dead_nodes describe the damage; return the animations that recolor the grid
        def show_state(dead_edges=(), dead_nodes=(), extra=()):
            live = energized(set(dead_edges), set(dead_nodes), extra)
            anims = []
            for e, ln in lines.items():
                if e in dead_edges:
                    anims.append(ln.animate.set_stroke(INK_3, 3, opacity=0.25))
                elif e[0] in live and e[1] in live:
                    anims.append(ln.animate.set_stroke(ACCENT, 4, opacity=1))
                else:
                    anims.append(ln.animate.set_stroke(INK_3, 3, opacity=0.7))
            for n, m in nodes.items():
                on = n in live
                if n in dead_nodes:
                    anims.append(m.animate.set_fill(LINE, 1).set_stroke(BREAK, 2))
                else:
                    anims.append(m.animate.set_fill(ACCENT if on else SURFACE, 1).set_stroke(ACCENT if on else INK_3, 2))
            return anims, live

        def pulse(dead_edges=(), extra_lines=()):
            live = energized(set(dead_edges), set())
            flashes = []
            for e, ln in list(lines.items()) + list(extra_lines):
                if e not in dead_edges and e[0] in live and e[1] in live:
                    flashes.append(ShowPassingFlash(ln.copy().set_stroke(WHITE, 6, opacity=0.9), time_width=0.35))
            return flashes

        def cross_at(e):
            p = lines[e].get_center()
            return VGroup(Line(p + UL * 0.16, p + DR * 0.16), Line(p + UR * 0.16, p + DL * 0.16)).set_stroke(BREAK, 5)

        homes_on = [None]

        def count(live):
            k = sum(1 for n in NODES if NODES[n][1] == "home" and n in live)
            t = label(f"{k} of 6 neighborhoods have power", 22, ACCENT if k == 6 else (BREAK if k < 4 else INK_2), weight=BOLD)
            t.to_corner(UR, buff=0.5)
            return t

        # ---------- Power on ----------
        anims, live = show_state()
        cnt = count(live)
        self.play(*anims, FadeIn(cnt), run_time=1.2)
        say("Power flows from the plants, through substations, out to neighborhoods.")
        self.play(*pulse(), run_time=1.4)
        self.wait(0.8)

        # ---------- N-1: one line fails ----------
        say("Engineers plan for N-1: the grid should survive any one failure.", wait=1.6)
        cut = ("S1", "S3")
        x1 = cross_at(cut)
        anims, live = show_state(dead_edges=[cut])
        self.play(Create(x1), *anims, run_time=1.0)
        say("A main line goes down. Power simply takes another path.")
        self.play(*pulse(dead_edges=[cut]), run_time=1.4)
        self.play(*pulse(dead_edges=[cut]), run_time=1.4)
        self.wait(0.6)

        # a plant trips too (one more single failure, after the line is fixed)
        anims, live = show_state()
        self.play(FadeOut(x1), *anims, run_time=0.8)
        anims, live = show_state(dead_nodes=["P2"])
        self.play(*anims, run_time=1.0)
        say("A power plant trips? The others pick up the load.")
        self.play(*pulse(dead_edges=[("P2", "S2")]), run_time=1.4)
        self.wait(1.0)
        anims, live = show_state()
        self.play(*anims, run_time=0.8)
        self.wait(0.4)

        # ---------- The hurricane ----------
        say("A hurricane doesn't break one thing. It breaks dozens at once.", wait=0.6)

        def spiral():
            arms = VGroup()
            for k in range(3):
                arm = ParametricFunction(lambda t, k=k: np.array([
                    0.12 * t * np.cos(t + k * 2 * PI / 3), 0.12 * t * np.sin(t + k * 2 * PI / 3), 0]),
                    t_range=[0.5, 7.5], stroke_color=INK_2, stroke_width=4)
                arms.add(arm)
            arms.add(Dot(radius=0.12, color=INK_2))
            return arms

        storm = spiral().move_to([7.8, 0.3, 0])
        storm_hits = [("S3", "H1"), ("S3", "H2"), ("S4", "H5"), ("S4", "H6"), ("S4", "S3")]
        self.add(storm)
        self.play(storm.animate.move_to([2.6, 0.2, 0]).rotate(-3 * PI), run_time=2.2, rate_func=smooth)
        xs = VGroup(*[cross_at(e) for e in storm_hits])
        anims, live = show_state(dead_edges=storm_hits)
        new_cnt = count(live)
        self.play(LaggedStart(*[Create(x) for x in xs], lag_ratio=0.15), *anims,
                  Transform(cnt, new_cnt), storm.animate.rotate(-PI).set_opacity(0.4), run_time=1.6)
        self.play(FadeOut(storm, shift=LEFT * 1.5))
        say("Most damage hits the last-mile lines to neighborhoods.", "Those usually have no backup path, so rerouting can't help.", wait=3.2)

        # ---------- Restoration ----------
        say("Crews restore the lines that serve the most people first.")
        order = [("S4", "S3"), ("S3", "H1"), ("S3", "H2"), ("S4", "H5"), ("S4", "H6")]
        dead = list(storm_hits)
        for e in order:
            dead.remove(e)
            i = storm_hits.index(e)
            anims, live = show_state(dead_edges=dead)
            self.play(FadeOut(xs[i]), *anims, Transform(cnt, count(live)), run_time=0.7)
        self.wait(0.8)

        # ---------- Hardening ----------
        say("Hardening: bury some lines and add second paths.", wait=0.4)
        buried = [("S3", "H1"), ("S4", "H6")]
        under = VGroup()
        for e in buried:
            dl = DashedLine(lines[e].get_start(), lines[e].get_end(), dash_length=0.12).set_stroke(ACCENT, 4)
            under.add(dl)
        tie_edges = [("H4", "H5")]
        ties = {}
        for a, b in tie_edges:
            arc = ArcBetweenPoints(pos(a) + RIGHT * 0.25, pos(b) + RIGHT * 0.25, angle=-PI / 2).set_stroke(ACCENT, 4)
            ties[(a, b)] = arc
        u_lab = label("buried", 16, INK_3, LABEL).next_to(under[0], UP, buff=0.05).shift(LEFT * 0.4)
        t_lab = label("second path", 16, INK_3, LABEL).next_to(ties[tie_edges[0]], RIGHT, buff=0.1)
        self.play(*[ReplacementTransform(lines[e], under[i]) for i, e in enumerate(buried)],
                  *[Create(a) for a in ties.values()], FadeIn(u_lab), FadeIn(t_lab), run_time=1.6)
        for i, e in enumerate(buried):
            lines[e] = under[i]
        self.wait(1.0)

        say("Same storm, again.")
        storm = spiral().move_to([7.8, 0.3, 0])
        self.add(storm)
        self.play(storm.animate.move_to([2.6, 0.2, 0]).rotate(-3 * PI), run_time=2.0, rate_func=smooth)
        # The same five lines get hit, but buried lines survive and the ties give backup paths.
        hit_now = [e for e in storm_hits if e not in buried]
        xs2 = VGroup(*[cross_at(e) for e in hit_now])
        live = energized(set(hit_now), set(), tie_edges)
        anims = []
        for e, ln in lines.items():
            if e in hit_now:
                anims.append(ln.animate.set_stroke(INK_3, 3, opacity=0.25))
        for n, m in nodes.items():
            if NODES[n][1] == "home" and n not in live:
                anims.append(m.animate.set_fill(SURFACE, 1).set_stroke(INK_3, 2))
        self.play(LaggedStart(*[Create(x) for x in xs2], lag_ratio=0.15), *anims,
                  Transform(cnt, count(live)), storm.animate.rotate(-PI).set_opacity(0.4), run_time=1.6)
        self.play(FadeOut(storm, shift=LEFT * 1.5))
        say("Fewer neighborhoods go dark, and the ones that do come back sooner.",
            "Hardening can't stop a storm. It shrinks the damage.", wait=3.4)

        # ---------- Real numbers ----------
        grid_all = VGroup(*nodes.values(), *lines.values(), *ties.values(), xs2, u_lab, t_lab, cols, cnt)
        self.play(FadeOut(grid_all), FadeOut(caption[0]))
        caption[0] = None

        def stat(big, small, color):
            b = label(big, 60, color, SERIF)
            s = label(small, 22, INK_2)
            return VGroup(b, s).arrange(DOWN, buff=0.2)

        head = label("Florida: time without power per customer, per year", 26, INK)
        s1 = stat("65 min", "2025, normal days", ACCENT)
        s2 = stat("45 hours", "2017, the year of Hurricane Irma", BREAK)
        row = VGroup(s1, s2).arrange(RIGHT, buff=2.0)
        block = VGroup(head, row).arrange(DOWN, buff=0.8).shift(UP * 0.3)
        src = label("Source: EIA Electric Power Annual, Table 11.4", 18, INK_3)
        src.next_to(block, DOWN, buff=0.7)
        self.play(FadeIn(head, shift=UP * 0.1))
        self.play(FadeIn(s1, shift=UP * 0.15))
        self.wait(0.8)
        self.play(FadeIn(s2, shift=UP * 0.15), FadeIn(src))
        self.wait(2.6)
        url = label("Read more: gubbgub.github.io/plugged-in.html", 22, ACCENT).to_edge(DOWN, buff=0.5)
        self.play(FadeIn(url, shift=UP * 0.1))
        self.wait(2.2)
