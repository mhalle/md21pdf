"""CLI interface for md21pdf."""

from pathlib import Path

import click

from md21pdf.converter import MarkdownToPDF
from md21pdf.styles import Style
from md21pdf.stylesheets import get_stylesheet, list_stylesheets


def _apply_style(st: Style, style_name: str) -> Style:
    """Apply a style file or bundled name onto an existing Style."""
    style_path = Path(style_name)
    if style_path.is_file():
        st._apply_css(style_path.read_text(encoding="utf-8"))
    else:
        try:
            resolved = get_stylesheet(style_name)
            st._apply_css(Path(resolved).read_text(encoding="utf-8"))
        except FileNotFoundError:
            available = list_stylesheets()
            raise click.BadParameter(
                f"'{style_name}' is not a file or bundled style. "
                f"Available: {', '.join(available)}",
                param_hint="'--style'",
            )
    return st


def _build_style(style_names: tuple[str, ...], css: str | None,
                 scale: float | None, font_size: float | None,
                 margin: float | None, page_width: float | None) -> Style:
    """Build a Style from multiple --style and --css options."""
    st = Style()
    for name in style_names:
        _apply_style(st, name)
    if css:
        st._apply_css(css)
    if scale is not None:
        st.scale_fonts(scale)
    if font_size is not None:
        st.body_size = font_size
    if margin is not None:
        st.margin_top = margin
        st.margin_bottom = margin
        st.margin_left = margin
        st.margin_right = margin
    if page_width is not None:
        st.page_width = page_width
    return st


def _convert_one(input_file: Path, output: Path | None, output_dir: Path | None,
                 st: Style, page_size: str | None, toc: bool) -> None:
    """Convert a single file."""
    if output is None:
        if output_dir:
            out_path = output_dir / input_file.with_suffix(".pdf").name
        else:
            out_path = input_file.with_suffix(".pdf")
    else:
        out_path = output
    converter = MarkdownToPDF(style=st, page_size=page_size, toc=toc)
    converter.convert_file(input_file, out_path)
    click.echo(f"Created {out_path}")


@click.command()
@click.argument("input_files", nargs=-1, type=click.Path(path_type=Path))
@click.option("-o", "--output", type=click.Path(path_type=Path), default=None, help="Output PDF path (single file only).")
@click.option("-d", "--output-dir", type=click.Path(path_type=Path), default=None, help="Output directory.")
@click.option("--batch", is_flag=True, default=False, help="Convert all .md files in the input directory.")
@click.option("--style", "style_names", multiple=True, help="CSS style file or bundled name (repeatable, applied in order).")
@click.option("--css", default=None, help="Inline CSS overrides (applied after --style).")
@click.option("--page-size", type=click.Choice(["Letter", "A4"], case_sensitive=False), default=None, help="Fixed page size (default: single continuous page).")
@click.option("--page-width", type=float, default=None, help="Page width in mm (default: 210mm/A4 or 215.9mm/Letter).")
@click.option("--font-size", type=float, default=None, help="Body font size in pt.")
@click.option("--margin", type=float, default=None, help="Uniform margin in mm.")
@click.option("--scale", type=float, default=None, help="Font scale factor (e.g. 0.9 for 90%, 1.2 for 120%).")
@click.option("--toc", is_flag=True, default=False, help="Generate a Table of Contents at the top.")
@click.option("--list-styles", is_flag=True, default=False, help="List available bundled stylesheets and exit.")
def main(input_files: tuple[Path, ...], output: Path | None, output_dir: Path | None, batch: bool,
         style_names: tuple[str, ...], css: str | None, page_size: str | None, page_width: float | None,
         font_size: float | None, margin: float | None, scale: float | None, toc: bool, list_styles: bool) -> None:
    """Convert Markdown file(s) to PDF."""
    if list_styles:
        styles = list_stylesheets()
        if styles:
            click.echo("Available stylesheets:")
            for name in styles:
                click.echo(f"  {name}")
        else:
            click.echo("No bundled stylesheets found.")
        return

    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)

    st = _build_style(style_names, css, scale, font_size, margin, page_width)

    if batch:
        src_dir = Path(input_files[0]) if input_files else Path(".")
        if not src_dir.is_dir():
            raise click.UsageError(f"'{src_dir}' is not a directory. --batch requires a directory (or omit for current dir).")
        md_files = sorted(src_dir.glob("*.md"))
        if not md_files:
            click.echo(f"No .md files found in {src_dir}")
            return
        count = 0
        for md_file in md_files:
            try:
                _convert_one(md_file, None, output_dir, st, page_size, toc)
                count += 1
            except Exception as e:
                click.echo(f"Error converting {md_file}: {e}", err=True)
        click.echo(f"Converted {count}/{len(md_files)} files.")
        return

    if not input_files:
        raise click.UsageError("Missing argument 'INPUT_FILES'.")

    if output and len(input_files) > 1:
        raise click.UsageError("-o/--output cannot be used with multiple input files. Use -d/--output-dir instead.")

    for input_file in input_files:
        if not input_file.exists():
            click.echo(f"Skipping {input_file}: file not found.", err=True)
            continue
        try:
            _convert_one(input_file, output, output_dir, st, page_size, toc)
        except Exception as e:
            click.echo(f"Error converting {input_file}: {e}", err=True)
