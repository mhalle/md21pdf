"""md21pdf - Convert Markdown to PDF."""

from pathlib import Path

from md21pdf.converter import MarkdownToPDF
from md21pdf.styles import DEFAULT_CSS, Style
from md21pdf.stylesheets import get_stylesheet, list_stylesheets


def convert(input_path: str | Path, output_path: str | Path | None = None,
            *, style: str | list[str] | None = None, css: str | None = None,
            page_size: str | None = None, page_width: float | None = None,
            toc: bool = False, scale: float | None = None) -> Path:
    """Convert a Markdown file to PDF.

    Args:
        input_path: Path to the input .md file.
        output_path: Path for the output PDF. Defaults to input with .pdf extension.
        style: Bundled style name, path to CSS file, or list of either (applied in order).
        css: Inline CSS string for styling overrides (applied after styles).
        page_size: "Letter" or "A4" for paginated output, None for continuous page.
        page_width: Page width in mm (overrides page_size width).
        toc: Generate a Table of Contents.
        scale: Font scale factor (e.g. 0.9 for 90%).

    Returns:
        Path to the created PDF file.
    """
    input_path = Path(input_path)
    if output_path is None:
        output_path = input_path.with_suffix(".pdf")
    else:
        output_path = Path(output_path)

    st = Style()
    styles = [style] if isinstance(style, str) else (style or [])
    for s_name in styles:
        style_path = Path(s_name)
        if style_path.is_file():
            st._apply_css(style_path.read_text(encoding="utf-8"))
        else:
            resolved = get_stylesheet(s_name)
            st._apply_css(Path(resolved).read_text(encoding="utf-8"))
    if css:
        st._apply_css(css)
    if scale is not None:
        st.scale_fonts(scale)
    if page_width is not None:
        st.page_width = page_width

    converter = MarkdownToPDF(style=st, page_size=page_size, toc=toc)
    converter.convert_file(input_path, output_path)
    return output_path


__all__ = ["convert", "DEFAULT_CSS", "MarkdownToPDF", "Style",
           "get_stylesheet", "list_stylesheets"]
