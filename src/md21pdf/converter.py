"""Core Markdown to PDF converter."""

import os
import re
import tempfile
from pathlib import Path

from fpdf import FPDF
from markdown_it import MarkdownIt
from mdit_py_plugins.dollarmath import dollarmath_plugin
from mdit_py_plugins.tasklists import tasklists_plugin
from mdit_py_plugins.footnote import footnote_plugin
from mdit_py_plugins.deflist import deflist_plugin
from mdit_py_plugins.subscript import sub_plugin

from md21pdf.mathrender import render_math
from md21pdf.styles import Style


class _PDF(FPDF):
    """FPDF subclass that supports page background color."""
    _page_bg_color: tuple[int, int, int] | None = None

    def header(self):
        if self._page_bg_color:
            self.set_fill_color(*self._page_bg_color)
            self.rect(0, 0, self.w, self.h, style="F")
            self.set_fill_color(0, 0, 0)

# Unicode chars that aren't in latin-1, mapped to safe replacements
_UNICODE_REPLACEMENTS = {
    "\u2014": "--",   # em dash
    "\u2013": "-",    # en dash
    "\u2018": "'",    # left single quote
    "\u2019": "'",    # right single quote
    "\u201c": '"',    # left double quote
    "\u201d": '"',    # right double quote
    "\u2026": "...",  # ellipsis
    "\u2022": "-",    # bullet
    "\u00a0": " ",    # non-breaking space
    "\u0153": "oe",   # œ ligature
    "\u0152": "OE",   # Œ ligature
    "\u00e6": "ae",   # æ ligature
    "\u00c6": "AE",   # Æ ligature
    "\u2032": "'",    # prime
    "\u2033": '"',    # double prime
    "\u2010": "-",    # hyphen
    "\u2011": "-",    # non-breaking hyphen
    "\u2012": "-",    # figure dash
    "\u2015": "--",   # horizontal bar
    "\u2212": "-",    # minus sign
    "\u00b7": ".",    # middle dot
    "\u2027": ".",    # hyphenation point
    "\u200b": "",     # zero-width space
    "\u200c": "",     # zero-width non-joiner
    "\u200d": "",     # zero-width joiner
    "\ufeff": "",     # BOM / zero-width no-break space
    "\u00ad": "",     # soft hyphen
}


def _sanitize_text(text: str) -> str:
    for char, replacement in _UNICODE_REPLACEMENTS.items():
        text = text.replace(char, replacement)
    # Replace any remaining non-latin-1 characters with best-effort ASCII
    try:
        text.encode("latin-1")
    except UnicodeEncodeError:
        cleaned = []
        for ch in text:
            try:
                ch.encode("latin-1")
                cleaned.append(ch)
            except UnicodeEncodeError:
                # Try unicode decomposition (e.g. accented chars)
                import unicodedata
                nfkd = unicodedata.normalize("NFKD", ch)
                ascii_approx = nfkd.encode("latin-1", errors="ignore").decode("latin-1")
                cleaned.append(ascii_approx if ascii_approx else "?")
        text = "".join(cleaned)
    return text


def _apply_text_transform(text: str, transform: str | None) -> str:
    if transform == "uppercase":
        return text.upper()
    elif transform == "lowercase":
        return text.lower()
    elif transform == "capitalize":
        return text.title()
    return text


# Symbol definitions: (char, font_or_None)
# None means use body font; a string means switch to that font for the marker
_SYMBOL_CHARS: dict[str, tuple[str, str | None]] = {
    "disc": ("l", "ZapfDingbats"),           # filled circle ●
    "circle": ("m", "ZapfDingbats"),         # open circle ○
    "square": ("n", "ZapfDingbats"),         # filled square ■
    "square-open": ("q", "ZapfDingbats"),    # open square ☐
    "diamond": ("u", "ZapfDingbats"),        # filled diamond ◆
    "diamond-open": ("r", "ZapfDingbats"),   # open diamond ◇
    "check": ("4", "ZapfDingbats"),          # heavy check mark ✔
    "check-light": ("3", "ZapfDingbats"),    # light check mark ✓
    "cross": ("8", "ZapfDingbats"),          # cross mark ✘
    "star": ("H", "ZapfDingbats"),           # star ★
    "dash": ("-", None),
    "none": ("", None),
}

# Backwards compat alias
_BULLET_CHARS = _SYMBOL_CHARS

# Nesting cycle: disc -> circle -> square -> disc ...
_BULLET_CYCLE = ["disc", "circle", "square"]

# Ordered list formatters
def _format_ordered(n: int, style: str) -> str:
    if style == "lower-alpha":
        return chr(ord("a") + (n - 1) % 26) + "."
    if style == "upper-alpha":
        return chr(ord("A") + (n - 1) % 26) + "."
    if style == "lower-roman":
        return _to_roman(n).lower() + "."
    if style == "upper-roman":
        return _to_roman(n) + "."
    # decimal (default)
    return f"{n}."


def _to_roman(n: int) -> str:
    result = ""
    for value, numeral in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
                           (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
                           (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= value:
            result += numeral
            n -= value
    return result


# Pygments color map for syntax highlighting
_PYGMENTS_COLORS: dict[str, tuple[int, int, int]] = {}

def _get_pygments_color(token_type) -> tuple[int, int, int] | None:
    """Map a pygments token type to an RGB color."""
    from pygments import token as T
    _map = {
        T.Keyword: (0, 0, 180),
        T.Keyword.Constant: (0, 0, 180),
        T.Keyword.Declaration: (0, 0, 180),
        T.Keyword.Namespace: (0, 0, 180),
        T.Keyword.Type: (0, 100, 0),
        T.Name.Builtin: (0, 100, 180),
        T.Name.Function: (0, 0, 160),
        T.Name.Class: (0, 0, 160),
        T.Name.Decorator: (128, 0, 128),
        T.String: (0, 128, 0),
        T.String.Doc: (0, 128, 0),
        T.String.Interpol: (0, 128, 0),
        T.String.Escape: (128, 80, 0),
        T.Number: (128, 0, 0),
        T.Number.Integer: (128, 0, 0),
        T.Number.Float: (128, 0, 0),
        T.Comment: (128, 128, 128),
        T.Comment.Single: (128, 128, 128),
        T.Comment.Multiline: (128, 128, 128),
        T.Comment.Hashbang: (128, 128, 128),
        T.Operator: (0, 0, 0),
        T.Operator.Word: (0, 0, 180),
        T.Punctuation: (0, 0, 0),
        T.Literal: (128, 0, 0),
    }
    # Walk up the token type hierarchy
    tt = token_type
    while tt:
        if tt in _map:
            return _map[tt]
        tt = tt.parent
    return None


class MarkdownToPDF:
    """Converts Markdown text to PDF using markdown-it-py and fpdf2."""

    def __init__(self, style: Style | None = None, page_size: str | None = None,
                 toc: bool = False):
        self.style = style or Style()
        self._page_size_override = page_size
        self._toc = toc
        self.pdf: FPDF | None = None
        self._headings: list[tuple[int, str]] = []  # (level, text) for TOC
        self._in_dt = False

    def convert(self, md_text: str) -> None:
        md = MarkdownIt().enable("table").enable("strikethrough")
        dollarmath_plugin(md)
        tasklists_plugin(md)
        footnote_plugin(md)
        deflist_plugin(md)
        sub_plugin(md)
        tokens = md.parse(md_text)

        # Collect headings for TOC if enabled
        if self._toc:
            self._headings = []
            for j, tok in enumerate(tokens):
                if tok.type == "heading_open":
                    level = int(tok.tag[1])
                    # Next token should be inline with heading text
                    if j + 1 < len(tokens) and tokens[j + 1].type == "inline":
                        self._headings.append((level, tokens[j + 1].content))

        use_fixed = bool(self._page_size_override)
        page_fmt = self._page_size_override or self.style.page_size
        s = self.style
        if s.page_width:
            page_w = s.page_width
        elif page_fmt == "Letter":
            page_w = 215.9
        else:
            page_w = 210

        # PDF spec max page height: 14400 points = 5080mm
        MAX_PAGE_H = 5080

        if use_fixed:
            self.pdf = _PDF(format=page_fmt)
            self.pdf._page_bg_color = s.page_bg_color
            self.pdf.c_margin = 0
            self.pdf.set_margins(s.margin_left, s.margin_top, s.margin_right)
            self.pdf.set_auto_page_break(auto=True, margin=s.margin_bottom)
            self.pdf.add_page()
            self.pdf.set_text_color(*s.text_color)
            self.pdf.set_font(s.body_font, size=s.body_size)
            if self._toc:
                self._render_toc()
            self._render_tokens(tokens)
        else:
            # Two-pass: measure content height, then render on exact-sized page(s)
            measure_pdf = _PDF(format=(page_w, MAX_PAGE_H))
            measure_pdf.c_margin = 0
            measure_pdf.set_margins(s.margin_left, s.margin_top, s.margin_right)
            measure_pdf.set_auto_page_break(auto=False, margin=0)
            measure_pdf.add_page()
            measure_pdf.set_text_color(*s.text_color)
            measure_pdf.set_font(s.body_font, size=s.body_size)

            self.pdf = measure_pdf
            if self._toc:
                self._render_toc()
            self._render_tokens(tokens)
            content_h = measure_pdf.get_y() + s.margin_bottom

            if content_h <= MAX_PAGE_H:
                # Fits on one page — render at exact height
                self.pdf = _PDF(format=(page_w, content_h))
                self.pdf._page_bg_color = s.page_bg_color
                self.pdf.c_margin = 0
                self.pdf.set_margins(s.margin_left, s.margin_top, s.margin_right)
                self.pdf.set_auto_page_break(auto=False, margin=0)
                self.pdf.add_page()
                self.pdf.set_text_color(*s.text_color)
                self.pdf.set_font(s.body_font, size=s.body_size)
                if self._toc:
                    self._render_toc()
                self._render_tokens(tokens)
            else:
                # Content exceeds max page height — auto-split into pages
                self.pdf = _PDF(format=(page_w, MAX_PAGE_H))
                self.pdf._page_bg_color = s.page_bg_color
                self.pdf.c_margin = 0
                self.pdf.set_margins(s.margin_left, s.margin_top, s.margin_right)
                self.pdf.set_auto_page_break(auto=True, margin=s.margin_bottom)
                self.pdf.add_page()
                self.pdf.set_text_color(*s.text_color)
                self.pdf.set_font(s.body_font, size=s.body_size)
                if self._toc:
                    self._render_toc()
                self._render_tokens(tokens)

    def save(self, output_path: str | Path) -> None:
        if self.pdf is None:
            raise RuntimeError("No PDF generated yet. Call convert() first.")
        self.pdf.output(str(output_path))

    def convert_file(self, input_path: str | Path, output_path: str | Path) -> None:
        md_text = Path(input_path).read_text(encoding="utf-8")
        self.convert(md_text)
        self.save(output_path)

    # ── Internal rendering ──────────────────────────────────────────

    def _render_toc(self) -> None:
        """Render a Table of Contents from collected headings."""
        if not self._headings:
            return
        s = self.style
        line_h = self._line_h()
        # TOC title
        self.pdf.set_font(s.body_font, "B", s.h2_size)
        self.pdf.set_text_color(*s.heading_color)
        self.pdf.write(h=self._line_h(s.h2_size), text="Table of Contents")
        self.pdf.ln()
        self.pdf.ln(s.paragraph_spacing)
        self.pdf.set_text_color(*s.text_color)
        self.pdf.set_font(s.body_font, size=s.body_size)
        # Entries
        min_level = min(level for level, _ in self._headings)
        for level, text in self._headings:
            indent = (level - min_level) * 5
            self.pdf.set_x(s.margin_left + indent)
            self.pdf.write(h=line_h, text=_sanitize_text(text))
            self.pdf.ln()
        self.pdf.ln(s.paragraph_spacing * 2)
        # Draw separator
        y = self.pdf.get_y()
        self.pdf.set_draw_color(*s.hr_color)
        self.pdf.set_line_width(s.hr_thickness)
        self.pdf.line(s.margin_left, y, self.pdf.w - s.margin_right, y)
        self.pdf.set_line_width(0.2)
        self.pdf.ln(s.paragraph_spacing * 2)

    def _render_tokens(self, tokens: list) -> None:
        s = self.style
        i = 0
        in_heading = 0
        in_blockquote = False
        in_list: list[str] = []  # stack of "bullet" or "ordered"
        ordered_counters: list[int] = []
        bullet_depth = 0
        first_paragraph = True
        in_footnote_block = False
        in_footnote = False
        in_dd = False
        in_dt = False
        is_task_list_item = False

        while i < len(tokens):
            tok = tokens[i]
            ttype = tok.type
            tag = tok.tag if hasattr(tok, "tag") else ""

            # ── Headings ──
            if ttype == "heading_open":
                level = int(tag[1])
                in_heading = level
                if not first_paragraph:
                    self.pdf.ln(s.heading_before(level))
                first_paragraph = False
                self.pdf.set_text_color(*s.heading_color_for(level))
                size = getattr(s, f"h{level}_size")
                self.pdf.set_font(s.body_font, "B", size)
                heading_align = getattr(s, f"h{level}_align", None)
                heading_transform = getattr(s, f"h{level}_transform", None)

            elif ttype == "heading_close":
                level = in_heading
                if not heading_align or heading_align == "left":
                    self.pdf.ln()
                # Draw bottom border if configured
                border_w = getattr(s, f"h{level}_border_bottom")
                if border_w:
                    self.pdf.ln(1)
                    y = self.pdf.get_y()
                    border_c = getattr(s, f"h{level}_border_color")
                    self.pdf.set_draw_color(*(border_c or s.heading_color_for(level)))
                    self.pdf.set_line_width(border_w)
                    self.pdf.line(s.margin_left, y, self.pdf.w - s.margin_right, y)
                    self.pdf.set_line_width(0.2)
                self.pdf.ln(s.heading_after(level))
                in_heading = 0
                self.pdf.set_text_color(*s.text_color)
                self.pdf.set_font(s.body_font, size=s.body_size)

            # ── Paragraphs ──
            elif ttype == "paragraph_open":
                if not first_paragraph and not in_blockquote and not in_list and not in_footnote and not in_dd:
                    self.pdf.ln(s.paragraph_spacing)
                first_paragraph = False

            elif ttype == "paragraph_close":
                self.pdf.ln()

            # ── Inline content ──
            elif ttype == "inline":
                if in_heading and heading_align in ("center", "right"):
                    # Render aligned heading as a single cell
                    text = _apply_text_transform(tok.content or "", heading_transform)
                    size = getattr(s, f"h{in_heading}_size")
                    line_h = self._line_h(size)
                    align = "C" if heading_align == "center" else "R"
                    content_w = self.pdf.w - s.margin_left - s.margin_right
                    self.pdf.cell(w=content_w, h=line_h, text=_sanitize_text(text),
                                  align=align, new_x="LMARGIN", new_y="NEXT")
                elif in_heading and heading_transform and tok.children:
                    # Apply text transform to heading children
                    for child in tok.children:
                        if hasattr(child, 'content') and child.content:
                            child.content = _apply_text_transform(child.content, heading_transform)
                    self._render_inline(tok.children, in_heading, in_blockquote, in_list,
                                        in_footnote=in_footnote)
                elif tok.children:
                    self._render_inline(tok.children, in_heading, in_blockquote, in_list,
                                        in_footnote=in_footnote)
                elif tok.content:
                    self._write_text(tok.content)

            # ── Code blocks ──
            elif ttype == "fence" or ttype == "code_block":
                language = getattr(tok, "info", "").strip() if ttype == "fence" else ""
                if language:
                    self._render_highlighted_code_block(tok.content, language)
                else:
                    self._render_code_block(tok.content)

            # ── Math blocks ──
            elif ttype == "math_block":
                self._render_math_block(tok.content)

            # ── Blockquote ──
            elif ttype == "blockquote_open":
                in_blockquote = True
                if not first_paragraph:
                    spacing = s.blockquote_margin_top if s.blockquote_margin_top is not None else s.paragraph_spacing
                    self.pdf.ln(spacing)
                first_paragraph = False

            elif ttype == "blockquote_close":
                in_blockquote = False
                spacing = s.blockquote_margin_bottom if s.blockquote_margin_bottom is not None else s.paragraph_spacing * 0.5
                # Trim trailing line break from blockquote's paragraph_close, then add margin
                self.pdf.set_y(self.pdf.get_y() - self._line_h() + spacing)

            # ── Lists ──
            elif ttype == "bullet_list_open":
                bullet_depth += 1
                in_list.append("bullet")
                if not first_paragraph and len(in_list) == 1:
                    spacing = s.list_margin_top if s.list_margin_top is not None else s.paragraph_spacing
                    self.pdf.ln(spacing)
                first_paragraph = False

            elif ttype == "bullet_list_close":
                in_list.pop()
                bullet_depth -= 1
                if len(in_list) == 0 and s.list_margin_bottom is not None:
                    self.pdf.ln(s.list_margin_bottom)

            elif ttype == "ordered_list_open":
                in_list.append("ordered")
                ordered_counters.append(0)
                if not first_paragraph and len(in_list) == 1:
                    spacing = s.list_margin_top if s.list_margin_top is not None else s.paragraph_spacing
                    self.pdf.ln(spacing)
                first_paragraph = False

            elif ttype == "ordered_list_close":
                in_list.pop()
                ordered_counters.pop()
                if len(in_list) == 0 and s.list_margin_bottom is not None:
                    self.pdf.ln(s.list_margin_bottom)

            elif ttype == "list_item_open":
                # Check if this is a task list item
                is_task_list_item = False
                if tok.attrs and tok.attrs.get("class") == "task-list-item":
                    is_task_list_item = True

                indent = s.list_indent * len(in_list)
                self.pdf.set_x(s.margin_left + indent)
                line_h = self._line_h()

                if is_task_list_item:
                    # Don't render bullet marker; checkbox comes from html_inline
                    pass
                elif in_list and in_list[-1] == "ordered":
                    ordered_counters[-1] += 1
                    marker = _format_ordered(ordered_counters[-1], s.ordered_style) + " "
                    self.pdf.set_font(s.body_font, size=s.body_size)
                    marker_w = self.pdf.get_string_width(marker) + 1
                    self.pdf.cell(w=marker_w, h=line_h, text=marker, new_x="END")
                else:
                    # Pick bullet style: top-level uses configured style, deeper levels cycle
                    if bullet_depth == 1:
                        style_name = s.bullet_style
                    else:
                        cycle_idx = (bullet_depth - 1) % len(_BULLET_CYCLE)
                        style_name = _BULLET_CYCLE[cycle_idx]
                    char, font = _BULLET_CHARS.get(style_name, ("-", None))
                    if char:
                        bullet_font = font or s.body_font
                        bullet_size = s.body_size * (0.5 if font else 1.0)
                        self.pdf.set_font(bullet_font, size=bullet_size)
                        marker_w = self.pdf.get_string_width(char) + 1.5
                        self.pdf.cell(w=marker_w, h=line_h, text=char, new_x="END")
                    self.pdf.set_font(s.body_font, size=s.body_size)
                # Set left margin so wrapped lines align with text after the marker
                self.pdf.set_left_margin(self.pdf.get_x())

            elif ttype == "list_item_close":
                is_task_list_item = False
                self.pdf.set_left_margin(s.margin_left)

            # ── Definition Lists ──
            elif ttype == "dl_open":
                if not first_paragraph:
                    self.pdf.ln(s.paragraph_spacing)
                first_paragraph = False

            elif ttype == "dl_close":
                pass

            elif ttype == "dt_open":
                in_dt = True
                self._in_dt = True

            elif ttype == "dt_close":
                in_dt = False
                self._in_dt = False
                self.pdf.ln()
                self.pdf.set_font(s.body_font, size=s.body_size)

            elif ttype == "dd_open":
                in_dd = True
                self.pdf.set_x(s.margin_left + s.dl_indent)

            elif ttype == "dd_close":
                in_dd = False

            # ── Footnotes ──
            elif ttype == "footnote_block_open":
                in_footnote_block = True
                self.pdf.ln(s.paragraph_spacing * 2)
                # Draw short horizontal rule
                y = self.pdf.get_y()
                self.pdf.set_draw_color(*s.hr_color)
                self.pdf.set_line_width(0.3)
                rule_w = (self.pdf.w - s.margin_left - s.margin_right) * 0.3
                self.pdf.line(s.margin_left, y, s.margin_left + rule_w, y)
                self.pdf.set_line_width(0.2)
                self.pdf.ln(s.paragraph_spacing)

            elif ttype == "footnote_block_close":
                in_footnote_block = False
                fn_size = s.footnote_size or s.body_size
                self.pdf.set_font(s.body_font, size=fn_size)

            elif ttype == "footnote_open":
                in_footnote = True
                fn_size = s.footnote_size or (s.body_size * 0.85)
                self.pdf.set_font(s.body_font, size=fn_size)
                # Render footnote number
                label = tok.meta.get("label", "") if tok.meta else ""
                if label:
                    self.pdf.set_x(s.margin_left)
                    self.pdf.write(h=self._line_h(fn_size), text=f"{label}. ")

            elif ttype == "footnote_close":
                in_footnote = False
                self.pdf.set_font(s.body_font, size=s.body_size)

            elif ttype == "footnote_anchor":
                pass

            # ── Tables ──
            elif ttype == "table_open":
                # Collect all table data, then render at table_close
                table_headers = []
                table_rows = []
                table_aligns = []
                current_row = []
                current_align = []
                in_thead = False
                in_cell = False
                cell_text = ""
                cell_align = "LEFT"
                i += 1
                while i < len(tokens) and tokens[i].type != "table_close":
                    tt = tokens[i].type
                    if tt == "thead_open":
                        in_thead = True
                    elif tt == "thead_close":
                        in_thead = False
                    elif tt == "tr_open":
                        current_row = []
                        current_align = []
                    elif tt == "tr_close":
                        if in_thead:
                            table_headers = current_row
                            table_aligns = current_align
                        else:
                            table_rows.append(current_row)
                    elif tt in ("th_open", "td_open"):
                        in_cell = True
                        cell_text = ""
                        cell_align = "LEFT"
                        if tokens[i].attrs:
                            style_attr = tokens[i].attrs.get("style", "")
                            if "center" in style_attr:
                                cell_align = "CENTER"
                            elif "right" in style_attr:
                                cell_align = "RIGHT"
                    elif tt in ("th_close", "td_close"):
                        current_row.append(cell_text.strip())
                        current_align.append(cell_align)
                        in_cell = False
                    elif tt == "inline" and in_cell:
                        cell_text = tokens[i].content
                    i += 1
                # i is now at table_close, will be incremented at bottom of loop
                if not first_paragraph:
                    self.pdf.ln(s.paragraph_spacing)
                first_paragraph = False
                self._render_table(table_headers, table_rows, table_aligns)

            # ── Horizontal rule ──
            elif ttype == "hr":
                if not first_paragraph:
                    spacing = s.hr_margin_top if s.hr_margin_top is not None else s.paragraph_spacing
                    self.pdf.ln(spacing)
                first_paragraph = False
                y = self.pdf.get_y()
                self.pdf.set_draw_color(*s.hr_color)
                self.pdf.set_line_width(s.hr_thickness)
                self.pdf.line(
                    s.margin_left, y,
                    self.pdf.w - s.margin_right, y,
                )
                spacing = s.hr_margin_bottom if s.hr_margin_bottom is not None else s.paragraph_spacing
                self.pdf.ln(spacing)

            # ── HTML blocks ──
            elif ttype == "html_block":
                # Render as a code block
                content = tok.content.strip()
                if content:
                    self._render_code_block(content)

            i += 1

    def _render_inline(self, children: list, in_heading: int, in_blockquote: bool,
                       in_list: list[str], in_footnote: bool = False) -> None:
        s = self.style
        bold = in_heading > 0 or self._in_dt
        italic = False
        strikethrough = False
        underline = False
        subscript = False
        superscript = False
        mark = False
        in_link = False
        link_href = ""

        after_break = False
        for child in children:
            ct = child.type
            if ct != "softbreak":
                after_break = False

            if ct == "strong_open":
                bold = True
            elif ct == "strong_close":
                bold = in_heading > 0
            elif ct == "em_open":
                italic = True
            elif ct == "em_close":
                italic = False
            elif ct == "s_open":
                strikethrough = True
            elif ct == "s_close":
                strikethrough = False
            elif ct == "sub_open":
                subscript = True
            elif ct == "sub_close":
                subscript = False
            elif ct == "code_inline":
                self._render_inline_code(child.content)
            elif ct == "math_inline":
                self._render_math_inline(child.content)
            elif ct == "footnote_ref":
                # Render as superscript number
                label = child.meta.get("label", "?") if child.meta else "?"
                self._render_superscript_text(f"[{label}]")
            elif ct == "link_open":
                in_link = True
                link_href = ""
                if child.attrs:
                    link_href = child.attrs.get("href", "")
                self.pdf.set_text_color(*s.link_color)
            elif ct == "link_close":
                if link_href:
                    self.pdf.set_font(s.body_font, size=s.body_size)
                    self.pdf.set_text_color(*s.text_color)
                    self._write_text(f" ({link_href})")
                in_link = False
                self.pdf.set_text_color(*(s.blockquote_text_color if in_blockquote else s.text_color))
            elif ct == "image":
                self._render_image(child)
            elif ct == "softbreak":
                if after_break:
                    after_break = False
                    continue
                self._write_text(" ")
            elif ct == "hardbreak":
                self.pdf.ln()
                after_break = True
                continue
            elif ct == "html_inline":
                self._handle_html_inline(child.content)
                # Update state from HTML tags
                content = child.content.strip().lower()
                if content in ("<br>", "<br/>", "<br />"):
                    after_break = True
                elif content == "<sup>":
                    superscript = True
                elif content == "</sup>":
                    superscript = False
                elif content == "<sub>":
                    subscript = True
                elif content == "</sub>":
                    subscript = False
                elif content == "<u>":
                    underline = True
                elif content == "</u>":
                    underline = False
                elif content in ("<s>", "<del>", "<strike>"):
                    strikethrough = True
                elif content in ("</s>", "</del>", "</strike>"):
                    strikethrough = False
                elif content == "<mark>":
                    mark = True
                elif content == "</mark>":
                    mark = False
            elif ct == "text":
                if in_blockquote and not in_link:
                    self._render_blockquote_text(child.content, bold, italic)
                elif subscript:
                    self._render_subscript_text(child.content)
                elif superscript:
                    self._render_superscript_text(child.content)
                else:
                    font_size = s.body_size
                    if in_heading:
                        font_size = getattr(s, f"h{in_heading}_size")
                    elif in_footnote:
                        font_size = s.footnote_size or (s.body_size * 0.85)
                    custom_underline = underline and s.underline_color
                    self._set_style_font(bold, italic, in_heading, font_size=font_size,
                                         underline=underline and not custom_underline)
                    if mark:
                        self._render_marked_text(child.content, bold, italic, in_heading, font_size)
                    elif strikethrough:
                        self._render_strikethrough_text(child.content, font_size=font_size)
                    elif custom_underline:
                        self._render_underline_text(child.content, font_size=font_size)
                    else:
                        self._write_text(child.content, font_size=font_size)

    def _handle_html_inline(self, content: str) -> None:
        """Handle HTML inline tags that produce immediate output."""
        stripped = content.strip().lower()
        if stripped in ("<br>", "<br/>", "<br />"):
            self.pdf.ln()
        elif stripped.startswith("<input"):
            # Task list checkbox
            is_checked = "checked" in stripped
            self._render_checkbox(is_checked)

    def _render_checkbox(self, checked: bool) -> None:
        """Render a checkbox using configured symbols."""
        s = self.style
        line_h = self._line_h()
        symbol_name = s.checkbox_checked if checked else s.checkbox_unchecked
        char, font = _SYMBOL_CHARS.get(symbol_name, _SYMBOL_CHARS["check" if checked else "square-open"])
        if char:
            cb_font = font or s.body_font
            self.pdf.set_font(cb_font, size=s.body_size * 0.8)
            marker_w = self.pdf.get_string_width(char) + 1.5
            alt = "[x]" if checked else "[ ]"
            with self.pdf._marked_sequence(alt_text=alt):
                self.pdf.cell(w=marker_w, h=line_h, text=char, new_x="END")
        self.pdf.set_font(s.body_font, size=s.body_size)

    def _render_underline_text(self, text: str, font_size: float | None = None) -> None:
        """Render text with a colored underline."""
        s = self.style
        size = font_size or s.body_size
        line_h = self._line_h(size)
        sanitized = _sanitize_text(text)
        text_w = self.pdf.get_string_width(sanitized)
        x_start = self.pdf.get_x()
        y_pos = self.pdf.get_y()
        self.pdf.write(h=line_h, text=sanitized)
        glyph_offset = size * 0.16 / self.pdf.k
        extra_w = size * 0.08 / self.pdf.k
        line_y = y_pos + line_h * 0.92
        self.pdf.set_draw_color(*s.underline_color)
        self.pdf.set_line_width(s.underline_width)
        self.pdf.line(x_start + glyph_offset, line_y, x_start + text_w + glyph_offset + extra_w, line_y)
        self.pdf.set_draw_color(0, 0, 0)

    def _render_strikethrough_text(self, text: str, font_size: float | None = None) -> None:
        """Render text with a line through it."""
        s = self.style
        size = font_size or s.body_size
        line_h = self._line_h(size)
        sanitized = _sanitize_text(text)
        text_w = self.pdf.get_string_width(sanitized)
        x_start = self.pdf.get_x()
        y_pos = self.pdf.get_y()
        self.pdf.write(h=line_h, text=sanitized)
        # Draw line through text at vertical midpoint
        # Offset proportional to font size to compensate for glyph left side bearing
        glyph_offset = size * 0.16 / self.pdf.k
        extra_w = size * 0.08 / self.pdf.k
        line_y = y_pos + line_h * 0.5
        strike_color = s.strikethrough_color or s.text_color
        self.pdf.set_draw_color(*strike_color)
        self.pdf.set_line_width(s.strikethrough_width)
        self.pdf.line(x_start + glyph_offset, line_y, x_start + text_w + glyph_offset + extra_w, line_y)
        self.pdf.set_draw_color(0, 0, 0)

    def _render_subscript_text(self, text: str) -> None:
        """Render subscript text (smaller, shifted down)."""
        s = self.style
        sub_size = s.body_size * 0.7
        line_h = self._line_h()
        sanitized = _sanitize_text(text)
        x = self.pdf.get_x()
        y = self.pdf.get_y()
        self.pdf.set_font(s.body_font, size=sub_size)
        text_w = self.pdf.get_string_width(sanitized)
        # Draw shifted down
        self.pdf.set_xy(x, y + line_h * 0.4)
        self.pdf.cell(w=text_w, h=self._line_h(sub_size), text=sanitized, new_x="END")
        # Restore y, advance x past the text
        self.pdf.set_xy(x + text_w, y)
        self.pdf.set_font(s.body_font, size=s.body_size)

    def _render_superscript_text(self, text: str) -> None:
        """Render superscript text (smaller, shifted up)."""
        s = self.style
        sup_size = s.body_size * 0.7
        line_h = self._line_h()
        sanitized = _sanitize_text(text)
        x = self.pdf.get_x()
        y = self.pdf.get_y()
        self.pdf.set_font(s.body_font, size=sup_size)
        text_w = self.pdf.get_string_width(sanitized)
        # Draw shifted up
        self.pdf.set_xy(x, y - line_h * 0.25)
        self.pdf.cell(w=text_w, h=self._line_h(sup_size), text=sanitized, new_x="END")
        # Restore y, advance x past the text
        self.pdf.set_xy(x + text_w, y)
        self.pdf.set_font(s.body_font, size=s.body_size)

    def _render_marked_text(self, text: str, bold: bool, italic: bool,
                            in_heading: int, font_size: float) -> None:
        """Render highlighted/marked text with background color."""
        s = self.style
        line_h = self._line_h(font_size)
        sanitized = _sanitize_text(text)
        text_w = self.pdf.get_string_width(sanitized)
        x = self.pdf.get_x()
        y = self.pdf.get_y()
        # Draw background behind text, offset proportional to font size for glyph bearing
        glyph_offset = font_size * 0.16 / self.pdf.k
        extra_w = font_size * 0.08 / self.pdf.k
        self.pdf.set_fill_color(*s.highlight_color)
        self.pdf.rect(x + glyph_offset, y, text_w + extra_w, line_h, style="F")
        # Draw text on top of the background
        self.pdf.write(h=line_h, text=sanitized)

    def _set_style_font(self, bold: bool, italic: bool, in_heading: int,
                        font_size: float | None = None, underline: bool = False) -> None:
        s = self.style
        style_str = ""
        if bold:
            style_str += "B"
        if italic:
            style_str += "I"
        if underline:
            style_str += "U"
        if in_heading:
            size = getattr(s, f"h{in_heading}_size")
            self.pdf.set_font(s.body_font, style_str, size)
        else:
            size = font_size or s.body_size
            self.pdf.set_font(s.body_font, style_str, size)

    def _line_h(self, font_size_pt: float | None = None, line_height: float | None = None) -> float:
        """Convert font size and line-height ratio to mm for fpdf2."""
        s = self.style
        size = font_size_pt or s.body_size
        ratio = line_height if line_height is not None else s.body_line_height
        return size * ratio / self.pdf.k

    def _write_text(self, text: str, font_size: float | None = None) -> None:
        size = font_size or self.style.body_size
        line_h = self._line_h(size)
        sanitized = _sanitize_text(text)
        # Check if the first word fits on the remaining line.
        # If not, advance to the next line to avoid mid-word breaks.
        remaining = self.pdf.w - self.pdf.get_x() - self.style.margin_right
        if sanitized and remaining > 0:
            first_word = sanitized.split(" ", 1)[0] if " " in sanitized else sanitized
            first_word_w = self.pdf.get_string_width(first_word)
            full_line_w = self.pdf.w - self.pdf.l_margin - self.style.margin_right
            if first_word_w > remaining and first_word_w <= full_line_w:
                self.pdf.ln(line_h)
        self.pdf.write(h=line_h, text=sanitized)

    def _render_inline_code(self, text: str) -> None:
        s = self.style
        line_h = self._line_h()
        sanitized = _sanitize_text(text)
        self.pdf.set_font(s.code_font, size=s.code_size)
        self.pdf.write(h=line_h, text=sanitized)
        self.pdf.set_font(s.body_font, size=s.body_size)

    def _render_code_block(self, text: str) -> None:
        s = self.style
        spacing = s.code_margin_top if s.code_margin_top is not None else s.paragraph_spacing
        self.pdf.ln(spacing)
        self.pdf.set_font(s.code_font, size=s.code_size)

        padding = s.code_block_padding
        x_start = s.margin_left
        block_w = self.pdf.w - s.margin_left - s.margin_right

        lines = text.rstrip("\n").split("\n")
        line_h = self._line_h(s.code_size, line_height=1.2)

        total_h = line_h * len(lines) + 2 * padding
        rect_y = self.pdf.get_y()
        if s.code_bg_color:
            self.pdf.set_fill_color(*s.code_bg_color)
            self.pdf.rect(x_start, rect_y, block_w, total_h, style="F")
        if s.code_border_width and s.code_border_color:
            self.pdf.set_draw_color(*s.code_border_color)
            self.pdf.set_line_width(s.code_border_width)
            self.pdf.rect(x_start, rect_y, block_w, total_h, style="D")
            self.pdf.set_line_width(0.2)

        self.pdf.set_x(x_start + padding)
        self.pdf.set_y(self.pdf.get_y() + padding)

        for line in lines:
            self.pdf.set_x(x_start + padding)
            self.pdf.cell(w=0, h=line_h, text=_sanitize_text(line), new_x="LMARGIN", new_y="NEXT")

        self.pdf.set_y(self.pdf.get_y() + padding)
        if s.code_margin_bottom is not None:
            self.pdf.set_y(self.pdf.get_y() + s.code_margin_bottom)
        self.pdf.set_font(s.body_font, size=s.body_size)

    def _render_highlighted_code_block(self, text: str, language: str) -> None:
        """Render a code block with syntax highlighting using pygments."""
        try:
            from pygments import lex
            from pygments.lexers import get_lexer_by_name
            lexer = get_lexer_by_name(language, stripall=True)
        except Exception:
            self._render_code_block(text)
            return

        s = self.style
        spacing = s.code_margin_top if s.code_margin_top is not None else s.paragraph_spacing
        self.pdf.ln(spacing)
        self.pdf.set_font(s.code_font, size=s.code_size)

        padding = s.code_block_padding
        x_start = s.margin_left
        block_w = self.pdf.w - s.margin_left - s.margin_right

        lines = text.rstrip("\n").split("\n")
        line_h = self._line_h(s.code_size, line_height=1.2)

        total_h = line_h * len(lines) + 2 * padding
        rect_y = self.pdf.get_y()
        if s.code_bg_color:
            self.pdf.set_fill_color(*s.code_bg_color)
            self.pdf.rect(x_start, rect_y, block_w, total_h, style="F")
        if s.code_border_width and s.code_border_color:
            self.pdf.set_draw_color(*s.code_border_color)
            self.pdf.set_line_width(s.code_border_width)
            self.pdf.rect(x_start, rect_y, block_w, total_h, style="D")
            self.pdf.set_line_width(0.2)

        self.pdf.set_y(rect_y + padding)

        # Tokenize and render with colors
        self.pdf.set_font(s.code_font, size=s.code_size)
        self.pdf.set_x(x_start + padding)

        for token_type, token_value in lex(text.rstrip("\n"), lexer):
            color = _get_pygments_color(token_type)
            if color:
                self.pdf.set_text_color(*color)
            else:
                self.pdf.set_text_color(*s.text_color)

            # Handle multi-line tokens (e.g. multi-line strings)
            parts = token_value.split("\n")
            for j, part in enumerate(parts):
                if j > 0:
                    # New line
                    self.pdf.ln(line_h)
                    self.pdf.set_x(x_start + padding)
                if part:
                    sanitized = _sanitize_text(part)
                    self.pdf.cell(w=0, h=line_h, text=sanitized, new_x="END")

        self.pdf.set_y(self.pdf.get_y() + line_h + padding)
        if s.code_margin_bottom is not None:
            self.pdf.set_y(self.pdf.get_y() + s.code_margin_bottom)
        self.pdf.set_text_color(*s.text_color)
        self.pdf.set_font(s.body_font, size=s.body_size)

    def _render_blockquote_text(self, text: str, bold: bool, italic: bool) -> None:
        s = self.style
        bar_x = s.margin_left + s.blockquote_indent - 4
        y_start = self.pdf.get_y()
        line_h = self._line_h()

        self.pdf.set_x(s.margin_left + s.blockquote_indent)
        self.pdf.set_text_color(*s.blockquote_text_color)

        style_str = ""
        if bold:
            style_str += "B"
        if italic:
            style_str += "I"
        self.pdf.set_font(s.body_font, style_str, s.body_size)

        old_l_margin = self.pdf.l_margin
        self.pdf.set_left_margin(s.margin_left + s.blockquote_indent)
        self.pdf.write(h=line_h, text=_sanitize_text(text))
        self.pdf.ln()
        self.pdf.set_left_margin(old_l_margin)

        y_end = self.pdf.get_y()

        self.pdf.set_draw_color(*s.blockquote_bar_color)
        self.pdf.set_line_width(s.blockquote_bar_width)
        self.pdf.line(bar_x, y_start, bar_x, y_end)
        self.pdf.set_line_width(0.2)

        self.pdf.set_text_color(*s.text_color)

    def _render_math_inline(self, latex: str) -> None:
        """Render inline math as an image embedded in the text flow."""
        s = self.style
        try:
            img_path = render_math(latex, font_size_pt=s.body_size * 1.2, color=s.text_color)
            # Get image dimensions to scale properly
            from PIL import Image
            with Image.open(img_path) as img:
                img_w, img_h = img.size  # pixels
            dpi = 200
            w_mm = img_w / dpi * 25.4
            h_mm = img_h / dpi * 25.4
            # Scale to match body text height
            target_h = self._line_h() * 1.5
            if h_mm > target_h:
                scale = target_h / h_mm
                w_mm *= scale
                h_mm *= scale
            # Check if it fits on current line
            if self.pdf.get_x() + w_mm > self.pdf.w - s.margin_right:
                self.pdf.ln(self._line_h())
            y = self.pdf.get_y()
            # Vertically center on the line
            y_offset = (self._line_h() - h_mm) / 2
            self.pdf.image(img_path, x=self.pdf.get_x(), y=y + y_offset, w=w_mm, h=h_mm,
                           alt_text=latex)
            self.pdf.set_x(self.pdf.get_x() + w_mm + 0.5)
            os.unlink(img_path)
        except Exception:
            # Fallback: render as text
            self._write_text(f"${latex}$")

    def _render_math_block(self, latex: str) -> None:
        """Render display math as a centered image."""
        s = self.style
        self.pdf.ln(s.paragraph_spacing)
        try:
            img_path = render_math(latex, font_size_pt=s.body_size * 1.5, color=s.text_color)
            from PIL import Image
            with Image.open(img_path) as img:
                img_w, img_h = img.size
            dpi = 200
            w_mm = img_w / dpi * 25.4
            h_mm = img_h / dpi * 25.4
            # Cap width to page width
            max_w = self.pdf.epw
            if w_mm > max_w:
                scale = max_w / w_mm
                w_mm *= scale
                h_mm *= scale
            # Center horizontally
            x = s.margin_left + (self.pdf.epw - w_mm) / 2
            self.pdf.image(img_path, x=x, y=self.pdf.get_y(), w=w_mm, h=h_mm,
                           alt_text=latex)
            self.pdf.set_y(self.pdf.get_y() + h_mm)
            os.unlink(img_path)
        except Exception:
            # Fallback: render as code block
            self._render_code_block(f"$${latex}$$")

    def _render_table(self, headers: list[str], rows: list[list[str]], aligns: list[str]) -> None:
        """Render a markdown table with borders and text wrapping."""
        s = self.style
        n_cols = len(headers) if headers else (len(rows[0]) if rows else 0)
        if n_cols == 0:
            return

        line_h = self._line_h()
        wrap_h = self._line_h(line_height=1.1)  # tighter spacing for wrapped lines
        table_w = self.pdf.epw
        pad_x = 1.0  # mm horizontal cell padding
        pad_y = 1.5  # mm vertical cell padding

        # Sanitize headers/cells so width measurements don't choke on non-latin1 chars
        headers = [_sanitize_text(h) for h in headers]
        rows = [[_sanitize_text(c) for c in row] for row in rows]

        # Calculate column widths
        cm2 = 2 * self.pdf.c_margin
        self.pdf.set_font(s.body_font, "B", s.body_size)
        col_min = [0.0] * n_cols
        col_natural = [0.0] * n_cols
        for ci, h in enumerate(headers):
            col_natural[ci] = max(col_natural[ci], self.pdf.get_string_width(h) + 2 * pad_x + cm2)
            for word in h.split():
                col_min[ci] = max(col_min[ci], self.pdf.get_string_width(word) + 2 * pad_x + cm2)
        self.pdf.set_font(s.body_font, size=s.body_size)
        for row in rows:
            for ci, cell in enumerate(row):
                if ci < n_cols:
                    col_natural[ci] = max(col_natural[ci], self.pdf.get_string_width(cell) + 2 * pad_x + cm2)
                    for word in cell.split():
                        col_min[ci] = max(col_min[ci], self.pdf.get_string_width(word) + 2 * pad_x + cm2)

        col_widths = col_natural[:]
        total = sum(col_widths)
        if total > table_w:
            excess = total - table_w
            shrinkable = [max(0, col_widths[ci] - col_min[ci]) for ci in range(n_cols)]
            total_shrinkable = sum(shrinkable)
            if total_shrinkable > 0:
                ratio = min(1.0, excess / total_shrinkable)
                for ci in range(n_cols):
                    col_widths[ci] -= shrinkable[ci] * ratio
        else:
            extra = table_w - total
            col_widths = [w + extra / n_cols for w in col_widths]

        self.pdf.set_draw_color(200, 200, 200)
        self.pdf.set_line_width(0.3)
        x_start = s.margin_left

        def _row_height(texts: list[str], font_style: str = "") -> float:
            self.pdf.set_font(s.body_font, font_style, s.body_size)
            max_lines = 1
            for ci, txt in enumerate(texts):
                if ci >= n_cols:
                    break
                cell_w = col_widths[ci] - 2 * pad_x
                if cell_w <= 0:
                    continue
                words = _sanitize_text(txt).split()
                if not words:
                    continue
                lines = 1
                current_line = ""
                for word in words:
                    test = (current_line + " " + word).strip()
                    if self.pdf.get_string_width(test) > cell_w:
                        lines += 1
                        current_line = word
                    else:
                        current_line = test
                max_lines = max(max_lines, lines)
            text_h = line_h if max_lines == 1 else line_h + wrap_h * (max_lines - 1)
            return text_h + 2 * pad_y

        def _draw_row(texts: list[str], row_h: float, font_style: str = "", fill: bool = False) -> None:
            if fill:
                self.pdf.set_fill_color(245, 245, 245)
            y_start = self.pdf.get_y()
            x = x_start
            for ci in range(n_cols):
                if fill:
                    self.pdf.rect(x, y_start, col_widths[ci], row_h, style="DF")
                else:
                    self.pdf.rect(x, y_start, col_widths[ci], row_h, style="D")
                x += col_widths[ci]
            self.pdf.set_font(s.body_font, font_style, s.body_size)
            x = x_start
            for ci in range(n_cols):
                cell_text = _sanitize_text(texts[ci]) if ci < len(texts) else ""
                align = aligns[ci] if ci < len(aligns) else "LEFT"
                fpdf_align = {"LEFT": "L", "CENTER": "C", "RIGHT": "R"}[align]
                cell_w = col_widths[ci]
                self.pdf.set_xy(x + pad_x, y_start + pad_y)
                self.pdf.multi_cell(
                    w=cell_w - 2 * pad_x, h=wrap_h,
                    text=cell_text,
                    align=fpdf_align,
                    new_x="RIGHT", new_y="TOP",
                )
                x += cell_w
            self.pdf.set_y(y_start + row_h)

        if headers:
            row_h = _row_height(headers, "B")
            _draw_row(headers, row_h, font_style="B", fill=True)

        for row in rows:
            row_h = _row_height(row)
            _draw_row(row, row_h)

    def _render_image(self, token) -> None:
        src = ""
        if token.attrs:
            src = token.attrs.get("src", "")
        if not src:
            return
        if os.path.isfile(src):
            try:
                from PIL import Image as PILImage
                with PILImage.open(src) as pil_img:
                    orig_w, orig_h = pil_img.size
                max_w = self.pdf.epw
                img_w = min(max_w, 100)
                img_h = img_w * orig_h / orig_w
                x = self.style.margin_left + (self.pdf.epw - img_w) / 2
                self.pdf.ln(2)
                y = self.pdf.get_y()
                alt = getattr(token, 'content', '') or Path(src).name
                self.pdf.image(src, x=x, y=y, w=img_w, h=img_h, alt_text=alt)
                self.pdf.set_y(y + img_h)
            except Exception:
                self._write_text(f"[Image: {src}]")
        else:
            self._write_text(f"[Image: {src}]")
