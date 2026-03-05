"""Tests for md21pdf converter."""

import tempfile
from pathlib import Path

from md21pdf.converter import MarkdownToPDF
from md21pdf.styles import Style


def test_simple_conversion():
    converter = MarkdownToPDF()
    converter.convert("# Hello\n\nThis is a test.")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        converter.save(f.name)
        data = Path(f.name).read_bytes()
    assert data[:5] == b"%PDF-"
    assert len(data) > 100


def test_headings():
    md = "\n\n".join(f"{'#' * i} Heading {i}" for i in range(1, 7))
    converter = MarkdownToPDF()
    converter.convert(md)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        converter.save(f.name)
        assert Path(f.name).stat().st_size > 100


def test_code_block():
    md = "# Code\n\n```\nprint('hello')\nx = 1 + 2\n```\n"
    converter = MarkdownToPDF()
    converter.convert(md)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        converter.save(f.name)
        assert Path(f.name).stat().st_size > 100


def test_lists():
    md = "- Item 1\n- Item 2\n  - Nested\n\n1. First\n2. Second\n"
    converter = MarkdownToPDF()
    converter.convert(md)
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        converter.save(f.name)
        assert Path(f.name).stat().st_size > 100


def test_convert_file():
    sample = Path(__file__).parent / "sample.md"
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        converter = MarkdownToPDF()
        converter.convert_file(sample, f.name)
        assert Path(f.name).stat().st_size > 100


def test_fixed_page_size():
    converter = MarkdownToPDF(page_size="A4")
    converter.convert("# Test\n\nContent here.")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        converter.save(f.name)
        assert Path(f.name).stat().st_size > 100


def test_custom_style():
    style = Style(body_size=14, h1_size=30)
    converter = MarkdownToPDF(style=style)
    converter.convert("# Big Heading\n\nBig body text.")
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
        converter.save(f.name)
        assert Path(f.name).stat().st_size > 100
