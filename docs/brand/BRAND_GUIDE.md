# AIROS Brand Guide (v0.1)

Working brand: **AIROS — Talent & Work Intelligence** (a Jabady product).
Tagline: **Opportunity meets capability.**
Long-term descriptor: **The intelligence infrastructure for the future of work.**

## Colour tokens

Defined in `frontend/tailwind.config.ts` as `airos.*`.

| Token | Hex | Use |
| --- | --- | --- |
| `airos-navy` | `#101D31` | Primary text, primary buttons, headers |
| `airos-teal` | `#087E80` | Accent, links, focus rings, active states |
| `airos-paper` | `#F7F9FC` | Page and section background |
| `airos-slate` | `#526175` | Secondary text, captions |

Contrast (WCAG 2.2, measured with `scripts/contrast_check.py`):

- navy on paper: 16.03:1 (AAA)
- slate on paper: 5.99:1 (AA normal)
- white on teal: 4.88:1 (AA normal)
- white on navy: 16.91:1 (AAA)
- teal on paper: 4.62:1 (AA normal; do not use below 16px)

Run `python scripts/contrast_check.py` before adding a pair.

## Typography

- Schibsted Grotesk for the interface: headings, labels and body.
- Newsreader (`font-voice`) only for a person's own words: resumes, evidence and
  reasons for a decision. Never for interface text.
- Both are served from our own origin (`frontend/src/lib/fonts.ts`), under the
  SIL Open Font License.
- Body 16px minimum, line-height 1.5 or more.
- Heading tracking: -0.025em in the app, down to -0.04em for the large public
  headlines above 40px.

## The thread

A solid teal line joins a need to its evidence. A dashed grey line with an open
ring means nobody has shown it. Shape and text carry the meaning too, not
colour alone. Use it only for evidence.

## Motif

An original bridge mark: two supports, a span and a central pier. Meaning:
opportunity on one side, capability on the other, an inspection point in the
middle. It is drawn in code (`BridgeMark` in the public layout). No robot or
brain imagery.

## Voice

- Plain, specific, short. Say what the product does and what it does not do.
- No superlatives ("autonomous", "4x faster", "revolutionary") unless measured.
- Use "in development", "pilot", "blocked" honestly.
- Never imply a roadmap item is live.

## Imagery

- Real screenshots or clearly labelled concept previews.
- No stock "AI" imagery, no invented dashboards, no fake testimonials.

## Accessibility

- Focus states use `outline-airos-teal`, 2px, offset 2px.
- All interactive elements are keyboard reachable.
- Motion respects `prefers-reduced-motion` (existing CSS).
