"""Render LaTeX math expressions to images using matplotlib."""

import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import mathtext


def render_math(
    latex: str,
    font_size_pt: float = 11,
    dpi: int = 200,
    color: tuple[int, int, int] = (30, 30, 30),
) -> str:
    """Render a LaTeX math expression to a temporary PNG file.

    Returns the path to the PNG file.
    """
    # Normalize color to 0-1 range for matplotlib
    r, g, b = color[0] / 255, color[1] / 255, color[2] / 255

    fig = plt.figure(figsize=(0.01, 0.01))
    fig.patch.set_alpha(0)

    # Wrap in $ for matplotlib mathtext
    text = fig.text(
        0, 0,
        f"${latex.strip()}$",
        fontsize=font_size_pt,
        color=(r, g, b),
        math_fontfamily="cm",
    )

    # Render to get bounding box
    fig.canvas.draw()
    bbox = text.get_window_extent(fig.canvas.get_renderer())
    # Add small padding
    w = bbox.width / dpi + 0.02
    h = bbox.height / dpi + 0.02
    fig.set_size_inches(w, h)

    # Reposition text in the resized figure
    text.set_position((0.01 * dpi / (w * dpi), 0.01 * dpi / (h * dpi)))

    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    fig.savefig(tmp.name, dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)

    return tmp.name
