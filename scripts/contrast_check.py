"""Check WCAG contrast for the AIROS brand palette (run: python scripts/contrast_check.py)."""
from __future__ import annotations


def _lin(channel: int) -> float:
    c = channel / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    value = hex_color.lstrip("#")
    r, g, b = (int(value[i : i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def ratio(fg: str, bg: str) -> float:
    a, b = luminance(fg), luminance(bg)
    lighter, darker = max(a, b), min(a, b)
    return (lighter + 0.05) / (darker + 0.05)


PAIRS = [
    ("navy on paper", "#101D31", "#F7F9FC"),
    ("slate on paper", "#526175", "#F7F9FC"),
    ("white on teal", "#FFFFFF", "#087E80"),
    ("white on navy", "#FFFFFF", "#101D31"),
    ("teal on paper", "#087E80", "#F7F9FC"),
    # Dark mode (globals.css, .dark)
    ("text on dark page", "#F1F5F9", "#0B1728"),
    ("muted on dark page", "#A9B8C9", "#0B1728"),
    ("muted on dark panel", "#A9B8C9", "#12233A"),
    ("soft teal on dark page", "#6CCBC5", "#0B1728"),
    ("soft teal on dark panel", "#6CCBC5", "#12233A"),
    ("dark text on soft teal", "#0B1728", "#6CCBC5"),
]

if __name__ == "__main__":
    for label, fg, bg in PAIRS:
        value = ratio(fg, bg)
        grade = "AAA" if value >= 7 else "AA" if value >= 4.5 else "FAIL"
        print(f"{label:22s} {value:5.2f}:1  {grade}")
