"""Colors with a fixed meaning. .streamlit/config.toml repeats green, red and gray."""

POSITIVE = "#0E7A45"  # up
NEGATIVE = "#C62F36"  # down
NEUTRAL = "#5B6675"
NEUTRAL_LIGHT = "#C9CFD8"  # heatmap midpoint: must stay visible on white
ACCENT = "#0160FF"
HIGHLIGHT = "#FFE58F"  # keyword hits and the marker for your own portfolio
TEXT = "#0E1318"
POSITIVE_TINT = "#D5EFE0"
NEGATIVE_TINT = "#F8DADC"

def change_color(value):
    """CSS color for a change: green up, red down, gray when it shows as 0.00 or is missing."""
    shown = round(value, 2) if value == value else 0  # NaN is not equal to itself
    return f"color: {POSITIVE if shown > 0 else NEGATIVE if shown < 0 else NEUTRAL}"


STYLE = f"""
<style>
mark.topic {{background:{HIGHLIGHT};border-radius:2px;padding:1px 3px;color:{TEXT};}}
mark.topic .topic-score {{font-size:12px;padding-left:6px;opacity:.75;}}
.sentiment-badge {{display:inline-block;min-width:100px;color:#fff;font-size:13px;font-weight:600;
  letter-spacing:.04em;border-radius:3px;padding:6px 12px;text-align:center;}}
[data-testid="stMainBlockContainer"] {{padding-top:3rem;}}
[data-testid="stMainBlockContainer"] :is(h2, h3) {{color:{ACCENT};}}
.section-title, .section-title * {{color:{ACCENT} !important;margin-top:1.2rem;}}
[data-testid="stMetricValue"], [data-testid="stMetricDelta"] {{font-variant-numeric:tabular-nums;}}
</style>
"""
