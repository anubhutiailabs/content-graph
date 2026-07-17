#!/usr/bin/env python3
"""Generates assets/social-card.png — a 1200x630 (standard OG-image size)
card for the README banner and for sharing on social media. Draws directly
with PIL (no headless browser available), same 2x-supersample-then-downsample
approach as this project's chart tooling.

The terminal content is the exact citations example already verified and
used in README.md — nothing here is invented copy.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "social-card.png"

# --- palette (distinct from any one project's brand — this is the tool's own) ---
BG = "#0d0f12"
INK = "#f2f0ea"
INK_SECONDARY = "#9b988f"
INK_MUTED = "#67645c"
ACCENT = "#f2b134"          # terminal amber
BLUE = "#6fa8dc"            # third feature dot — kept off the red/green pair
GOOD = "#5fd77f"            # terminal green, for "Clean."
TERM_SURFACE = "#15171a"
TERM_BORDER = "#2a2d33"
DOT_RED = "#e6685c"
DOT_AMBER = "#f2b134"
DOT_GREEN = "#5fd77f"

FONT_DIR = "/usr/share/fonts/truetype/dejavu/"
W, H = 1200, 630
SCALE = 2


def S(x):
    return x * SCALE


def font(size, bold=False):
    name = "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"
    return ImageFont.truetype(FONT_DIR + name, size * SCALE)


def text_w_unscaled(d, s, f):
    """Width in UNSCALED px — f is already a SCALE'd font, so this divides
    back down. Every x-position built from a measured width must go through
    this, not text_w's raw (scaled) return value, or positions end up
    double-scaled once S() is applied to them."""
    bbox = d.textbbox((0, 0), s, font=f)
    return (bbox[2] - bbox[0]) / SCALE


def main():
    img = Image.new("RGB", (W * SCALE, H * SCALE), BG)
    d = ImageDraw.Draw(img)

    pad = 64

    d.text((S(pad), S(56)), "▸ open source · MIT license", font=font(15, bold=True), fill=ACCENT)
    d.text((S(pad), S(86)), "contentgraph", font=font(56, bold=True), fill=INK)

    tagline1 = "Relationship checks for a content corpus"
    tagline2 = "a code-structure graph can't see."
    d.text((S(pad), S(168)), tagline1, font=font(21), fill=INK_SECONDARY)
    d.text((S(pad), S(196)), tagline2, font=font(21), fill=INK_SECONDARY)

    features = [
        (ACCENT, "citations", "every reference resolves"),
        (GOOD, "coverage", "every post has a companion"),
        (BLUE, "term-scan", "repo-wide, with an allowlist"),
    ]
    col_w = (W - 2 * pad) / 3
    fy = 250
    for i, (color, name, desc) in enumerate(features):
        cx = pad + col_w * i
        r = 5
        d.ellipse([S(cx), S(fy + 8), S(cx + r * 2), S(fy + 8 + r * 2)], fill=color)
        d.text((S(cx + 22), S(fy)), name, font=font(19, bold=True), fill=INK)
        d.text((S(cx + 22), S(fy + 28)), desc, font=font(14), fill=INK_MUTED)

    # terminal window — one clean example, generously spaced, nothing tight
    term_top, term_bottom = 322, 560
    term_left, term_right = pad, W - pad
    d.rounded_rectangle(
        [S(term_left), S(term_top), S(term_right), S(term_bottom)],
        radius=S(10), fill=TERM_SURFACE, outline=TERM_BORDER, width=S(2),
    )
    chrome_y = term_top + 22
    for i, c in enumerate([DOT_RED, DOT_AMBER, DOT_GREEN]):
        cx = term_left + 24 + i * 22
        d.ellipse([S(cx - 6), S(chrome_y - 6), S(cx + 6), S(chrome_y + 6)], fill=c)
    d.line([(S(term_left), S(term_top + 44)), (S(term_right), S(term_top + 44))], fill=TERM_BORDER, width=S(2))

    tx = term_left + 28
    mono = font(19)
    mono_b = font(19, bold=True)
    ty = term_top + 90

    prompt = "$ "
    d.text((S(tx), S(ty)), prompt, font=mono_b, fill=ACCENT)
    d.text((S(tx + text_w_unscaled(d, prompt, mono_b)), S(ty)),
           "contentgraph citations docs --root .", font=mono, fill=INK)
    ty += 60

    d.text((S(tx), S(ty)), "Checked 3 path references across docs.", font=mono, fill=INK_SECONDARY)
    ty += 46

    prefix = "All citations resolve to real files. "
    d.text((S(tx), S(ty)), prefix, font=mono, fill=INK_SECONDARY)
    d.text((S(tx + text_w_unscaled(d, prefix, mono)), S(ty)), "Clean.", font=mono_b, fill=GOOD)

    # footer — clear of the terminal window, not touching it
    d.text((S(pad), S(586)), "pip install git+https://github.com/AnubhutiAILabs/content-graph.git",
           font=font(13), fill=INK_MUTED)
    d.text((S(W - pad), S(586)), "github.com/AnubhutiAILabs/content-graph",
           font=font(13, bold=True), fill=INK_SECONDARY, anchor="ra")

    img = img.resize((W, H), Image.LANCZOS)
    img.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
