"""Default styles and style configuration for PDF generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

# Font family aliases — CSS generic names map to fpdf2 built-in fonts
_FONT_ALIASES: dict[str, str] = {
    "serif": "Times",
    "sans-serif": "Helvetica",
    "sans": "Helvetica",
    "monospace": "Courier",
    "mono": "Courier",
    "times": "Times",
    "times new roman": "Times",
    "arial": "Helvetica",
    "helvetica": "Helvetica",
    "courier": "Courier",
    "courier new": "Courier",
}

# Every Style field is expressed here. Users override by supplying a CSS file
# with any subset of these rules. The same properties and selectors work both
# internally and externally.
DEFAULT_CSS = """\
@page {
    size: Letter;
    margin: 20mm;
}

body {
    font-family: Helvetica;
    font-size: 11pt;
    line-height: 1.4;
    color: #1e1e1e;
}

p {
    margin-bottom: 4mm;
}

h1 { font-size: 22pt; }
h2 { font-size: 16.5pt; }
h3 { font-size: 13.75pt; }
h4 { font-size: 11pt; }
h5 { font-size: 9.6pt; }
h6 { font-size: 9.35pt; }

h1, h2, h3, h4, h5, h6 {
    color: #141414;
    margin-top: 6mm;
    margin-bottom: 1mm;
}

code, pre {
    font-family: Courier;
    font-size: 9pt;
    background-color: #f0f0f0;
    padding: 3mm;
}

blockquote {
    color: #646464;
    border-left-color: #c8c8c8;
    border-left-width: 1.5mm;
    padding-left: 10mm;
}

ul {
    padding-left: 7mm;
    list-style-type: disc;
}

ol {
    padding-left: 7mm;
    list-style-type: decimal;
}

a {
    color: #0064c8;
}

hr {
    color: #c8c8c8;
    height: 0.5mm;
}
"""


@dataclass
class Style:
    """PDF style configuration. All defaults come from DEFAULT_CSS."""

    # Page settings
    page_size: str = ""
    margin_top: float = 0
    margin_bottom: float = 0
    margin_left: float = 0
    margin_right: float = 0
    page_width: float | None = None  # mm, None means use page_size default
    page_bg_color: tuple[int, int, int] | None = None
    font_scale: float | None = None

    # Body text
    body_font: str = ""
    body_size: float = 0
    body_line_height: float = 0

    # Heading sizes
    h1_size: float = 0
    h2_size: float = 0
    h3_size: float = 0
    h4_size: float = 0
    h5_size: float = 0
    h6_size: float = 0

    # Per-heading colors (None means use heading_color)
    h1_color: tuple[int, int, int] | None = None
    h2_color: tuple[int, int, int] | None = None
    h3_color: tuple[int, int, int] | None = None
    h4_color: tuple[int, int, int] | None = None
    h5_color: tuple[int, int, int] | None = None
    h6_color: tuple[int, int, int] | None = None

    # Per-heading spacing (None means use shared heading_spacing)
    h1_spacing_before: float | None = None
    h1_spacing_after: float | None = None
    h2_spacing_before: float | None = None
    h2_spacing_after: float | None = None
    h3_spacing_before: float | None = None
    h3_spacing_after: float | None = None
    h4_spacing_before: float | None = None
    h4_spacing_after: float | None = None
    h5_spacing_before: float | None = None
    h5_spacing_after: float | None = None
    h6_spacing_before: float | None = None
    h6_spacing_after: float | None = None

    # Per-heading alignment (None means left)
    h1_align: str | None = None
    h2_align: str | None = None
    h3_align: str | None = None
    h4_align: str | None = None
    h5_align: str | None = None
    h6_align: str | None = None

    # Per-heading text transform (None means none)
    h1_transform: str | None = None
    h2_transform: str | None = None
    h3_transform: str | None = None
    h4_transform: str | None = None
    h5_transform: str | None = None
    h6_transform: str | None = None

    # Heading borders
    h1_border_bottom: float = 0
    h2_border_bottom: float = 0
    h3_border_bottom: float = 0
    h4_border_bottom: float = 0
    h5_border_bottom: float = 0
    h6_border_bottom: float = 0
    h1_border_color: tuple[int, int, int] | None = None
    h2_border_color: tuple[int, int, int] | None = None
    h3_border_color: tuple[int, int, int] | None = None
    h4_border_color: tuple[int, int, int] | None = None
    h5_border_color: tuple[int, int, int] | None = None
    h6_border_color: tuple[int, int, int] | None = None

    # Heading spacing — shared defaults (mm)
    heading_spacing_before: float = 0
    heading_spacing_after: float = 0

    # Code
    code_font: str = ""
    code_size: float = 0
    code_bg_color: tuple[int, int, int] | None = None
    code_block_padding: float = 0
    code_border_color: tuple[int, int, int] | None = None
    code_border_width: float = 0

    # Colors
    text_color: tuple[int, int, int] = (0, 0, 0)
    heading_color: tuple[int, int, int] = (0, 0, 0)
    link_color: tuple[int, int, int] = (0, 0, 0)
    hr_color: tuple[int, int, int] = (0, 0, 0)

    # Underline & strikethrough
    underline_color: tuple[int, int, int] | None = None
    underline_width: float = 0.25
    strikethrough_color: tuple[int, int, int] | None = None
    strikethrough_width: float = 0.3

    # Blockquote
    blockquote_indent: float = 0
    blockquote_bar_width: float = 0
    blockquote_bar_color: tuple[int, int, int] = (0, 0, 0)
    blockquote_text_color: tuple[int, int, int] = (0, 0, 0)
    blockquote_margin_top: float | None = None
    blockquote_margin_bottom: float | None = None

    # List
    list_indent: float = 0
    bullet_style: str = "disc"       # disc, circle, square, dash, none
    ordered_style: str = "decimal"   # decimal, lower-alpha, upper-alpha, lower-roman, upper-roman
    list_margin_top: float | None = None
    list_margin_bottom: float | None = None

    # Paragraph spacing
    paragraph_spacing: float = 0

    # Code block spacing
    code_margin_top: float | None = None
    code_margin_bottom: float | None = None

    # Horizontal rule
    hr_thickness: float = 0
    hr_margin_top: float | None = None
    hr_margin_bottom: float | None = None

    # Footnotes
    footnote_size: float = 0  # 0 means auto (body_size * 0.85)

    # Definition lists
    dl_indent: float = 10

    # Highlight / mark
    highlight_color: tuple[int, int, int] = (255, 255, 0)

    # Checkbox symbols (task lists)
    checkbox_checked: str = "check"        # check, cross, square, disc, star, etc.
    checkbox_unchecked: str = "square-open" # square-open, circle, diamond-open, dash, etc.

    def scale_fonts(self, factor: float) -> None:
        """Multiply all font sizes and related spacing by the given factor."""
        self.body_size *= factor
        self.code_size *= factor
        self.code_block_padding *= factor
        self.paragraph_spacing *= factor
        self.heading_spacing_before *= factor
        self.heading_spacing_after *= factor
        self.list_indent *= factor
        self.blockquote_indent *= factor
        for i in range(1, 7):
            setattr(self, f"h{i}_size", getattr(self, f"h{i}_size") * factor)
            before = getattr(self, f"h{i}_spacing_before")
            after = getattr(self, f"h{i}_spacing_after")
            if before is not None:
                setattr(self, f"h{i}_spacing_before", before * factor)
            if after is not None:
                setattr(self, f"h{i}_spacing_after", after * factor)

    def heading_color_for(self, level: int) -> tuple[int, int, int]:
        per = getattr(self, f"h{level}_color")
        return per if per is not None else self.heading_color

    def heading_before(self, level: int) -> float:
        per = getattr(self, f"h{level}_spacing_before")
        return per if per is not None else self.heading_spacing_before

    def heading_after(self, level: int) -> float:
        per = getattr(self, f"h{level}_spacing_after")
        return per if per is not None else self.heading_spacing_after

    def __post_init__(self) -> None:
        """Apply DEFAULT_CSS to populate all fields."""
        self._apply_css(DEFAULT_CSS)

    @classmethod
    def from_css(cls, path: str | Path) -> Style:
        """Create a Style from DEFAULT_CSS, then apply overrides from a CSS file."""
        style = cls()
        css_text = Path(path).read_text(encoding="utf-8")
        style._apply_css(css_text)
        return style

    def _apply_css(self, css_text: str) -> None:
        import tinycss2

        rules = tinycss2.parse_stylesheet(css_text, skip_whitespace=True)

        for rule in rules:
            if rule.type == "at-rule" and rule.lower_at_keyword == "page":
                decls = tinycss2.parse_declaration_list(
                    rule.content, skip_whitespace=True
                )
                self._apply_page_rule(decls)
            elif rule.type == "qualified-rule":
                selector_str = tinycss2.serialize(rule.prelude).strip().lower()
                decls = tinycss2.parse_declaration_list(
                    rule.content, skip_whitespace=True
                )
                # Handle comma-separated selectors: "h1, h2, h3"
                for selector in selector_str.split(","):
                    selector = selector.strip()
                    if selector:
                        self._apply_rule(selector, decls)

        # Apply font scale if set in stylesheet (before CLI override)
        if self.font_scale is not None:
            self.scale_fonts(self.font_scale)
            self.font_scale = None  # prevent double-scaling

    def _apply_page_rule(self, declarations: list) -> None:
        for decl in declarations:
            if decl.type != "declaration":
                continue
            name = decl.lower_name
            if name == "size":
                v = _get_ident(decl.value)
                if v:
                    self.page_size = v
            elif name == "margin":
                vals = _get_dimensions(decl.value)
                if len(vals) == 1:
                    self.margin_top = self.margin_bottom = vals[0]
                    self.margin_left = self.margin_right = vals[0]
                elif len(vals) == 2:
                    self.margin_top = self.margin_bottom = vals[0]
                    self.margin_left = self.margin_right = vals[1]
                elif len(vals) == 3:
                    self.margin_top = vals[0]
                    self.margin_left = self.margin_right = vals[1]
                    self.margin_bottom = vals[2]
                elif len(vals) == 4:
                    self.margin_top = vals[0]
                    self.margin_right = vals[1]
                    self.margin_bottom = vals[2]
                    self.margin_left = vals[3]
            elif name == "margin-top":
                v = _get_dimension(decl.value)
                if v is not None:
                    self.margin_top = v
            elif name == "margin-bottom":
                v = _get_dimension(decl.value)
                if v is not None:
                    self.margin_bottom = v
            elif name == "margin-left":
                v = _get_dimension(decl.value)
                if v is not None:
                    self.margin_left = v
            elif name == "margin-right":
                v = _get_dimension(decl.value)
                if v is not None:
                    self.margin_right = v
            elif name == "background-color":
                c = _get_color(decl.value)
                if c:
                    self.page_bg_color = c
            elif name == "scale":
                v = _get_number(decl.value)
                if v is not None:
                    self.font_scale = v
            elif name == "width":
                v = _get_dimension(decl.value)
                if v is not None:
                    self.page_width = v

    def _apply_rule(self, selector: str, declarations: list) -> None:
        for decl in declarations:
            if decl.type != "declaration":
                continue
            name = decl.lower_name
            value = decl.value

            if selector == "body":
                self._apply_body(name, value)
            elif selector in ("h1", "h2", "h3", "h4", "h5", "h6"):
                self._apply_heading(selector, name, value)
            elif selector in ("code", "pre"):
                self._apply_code(name, value)
            elif selector == "blockquote":
                self._apply_blockquote(name, value)
            elif selector in ("ul", "ol"):
                self._apply_list(selector, name, value)
            elif selector == "p":
                self._apply_paragraph(name, value)
            elif selector == "a":
                self._apply_link(name, value)
            elif selector == "hr":
                self._apply_hr(name, value)
            elif selector == "mark":
                self._apply_mark(name, value)
            elif selector in ("dl", "dd"):
                self._apply_deflist(name, value)
            elif selector == "footnote":
                self._apply_footnote(name, value)
            elif selector == "checkbox":
                self._apply_checkbox(name, value)
            elif selector == "u":
                if name == "color":
                    c = _get_color(value)
                    if c:
                        self.underline_color = c
                elif name in ("width", "border-width"):
                    v = _get_dimension(value)
                    if v is not None:
                        self.underline_width = v
            elif selector in ("s", "del", "strike"):
                if name == "color":
                    c = _get_color(value)
                    if c:
                        self.strikethrough_color = c
                elif name in ("width", "border-width"):
                    v = _get_dimension(value)
                    if v is not None:
                        self.strikethrough_width = v

    def _apply_body(self, name: str, value: list) -> None:
        if name == "font-family":
            v = _get_font(value)
            if v:
                self.body_font = v
        elif name == "font-size":
            v = _get_dimension(value)
            if v is not None:
                self.body_size = v
        elif name == "color":
            c = _get_color(value)
            if c:
                self.text_color = c
        elif name == "line-height":
            v = _get_number(value)
            if v is not None:
                self.body_line_height = v

    def _apply_heading(self, selector: str, name: str, value: list) -> None:
        if name == "font-size":
            v = _get_dimension(value)
            if v is not None:
                setattr(self, f"{selector}_size", v)
        elif name == "color":
            c = _get_color(value)
            if c:
                # Set per-heading color
                setattr(self, f"{selector}_color", c)
                # Also update shared heading_color as fallback
                self.heading_color = c
        elif name == "margin-top":
            v = _get_dimension(value)
            if v is not None:
                setattr(self, f"{selector}_spacing_before", v)
                self.heading_spacing_before = v
        elif name == "margin-bottom":
            v = _get_dimension(value)
            if v is not None:
                setattr(self, f"{selector}_spacing_after", v)
                self.heading_spacing_after = v
        elif name == "border-bottom-width":
            v = _get_dimension(value)
            if v is not None:
                setattr(self, f"{selector}_border_bottom", v)
        elif name == "border-bottom-color":
            c = _get_color(value)
            if c:
                setattr(self, f"{selector}_border_color", c)
        elif name == "text-align":
            v = _get_ident(value)
            if v in ("left", "center", "right"):
                setattr(self, f"{selector}_align", v)
        elif name == "text-transform":
            v = _get_ident(value)
            if v in ("uppercase", "lowercase", "capitalize", "none"):
                setattr(self, f"{selector}_transform", v if v != "none" else None)

    def _apply_code(self, name: str, value: list) -> None:
        if name == "font-family":
            v = _get_font(value)
            if v:
                self.code_font = v
        elif name == "font-size":
            v = _get_dimension(value)
            if v is not None:
                self.code_size = v
        elif name == "background-color":
            ident = _get_ident(value)
            if ident in ("none", "transparent"):
                self.code_bg_color = None
            else:
                c = _get_color(value)
                if c:
                    self.code_bg_color = c
        elif name == "padding":
            v = _get_dimension(value)
            if v is not None:
                self.code_block_padding = v
        elif name == "border-color":
            c = _get_color(value)
            if c:
                self.code_border_color = c
        elif name == "border-width":
            v = _get_dimension(value)
            if v is not None:
                self.code_border_width = v
        elif name == "margin-top":
            v = _get_dimension(value)
            if v is not None:
                self.code_margin_top = v
        elif name == "margin-bottom":
            v = _get_dimension(value)
            if v is not None:
                self.code_margin_bottom = v

    def _apply_blockquote(self, name: str, value: list) -> None:
        if name == "color":
            c = _get_color(value)
            if c:
                self.blockquote_text_color = c
        elif name == "border-left-color":
            c = _get_color(value)
            if c:
                self.blockquote_bar_color = c
        elif name == "border-left-width":
            v = _get_dimension(value)
            if v is not None:
                self.blockquote_bar_width = v
        elif name in ("padding-left", "margin-left"):
            v = _get_dimension(value)
            if v is not None:
                self.blockquote_indent = v
        elif name == "margin-top":
            v = _get_dimension(value)
            if v is not None:
                self.blockquote_margin_top = v
        elif name == "margin-bottom":
            v = _get_dimension(value)
            if v is not None:
                self.blockquote_margin_bottom = v

    def _apply_list(self, selector: str, name: str, value: list) -> None:
        if name in ("padding-left", "margin-left"):
            v = _get_dimension(value)
            if v is not None:
                self.list_indent = v
        elif name == "list-style-type":
            v = _get_ident(value)
            if v:
                if selector == "ul":
                    self.bullet_style = v
                elif selector == "ol":
                    self.ordered_style = v
        elif name == "margin-top":
            v = _get_dimension(value)
            if v is not None:
                self.list_margin_top = v
        elif name == "margin-bottom":
            v = _get_dimension(value)
            if v is not None:
                self.list_margin_bottom = v

    def _apply_paragraph(self, name: str, value: list) -> None:
        if name in ("margin-bottom", "margin"):
            v = _get_dimension(value)
            if v is not None:
                self.paragraph_spacing = v

    def _apply_link(self, name: str, value: list) -> None:
        if name == "color":
            c = _get_color(value)
            if c:
                self.link_color = c

    def _apply_mark(self, name: str, value: list) -> None:
        if name == "background-color":
            c = _get_color(value)
            if c:
                self.highlight_color = c

    def _apply_deflist(self, name: str, value: list) -> None:
        if name in ("padding-left", "margin-left"):
            v = _get_dimension(value)
            if v is not None:
                self.dl_indent = v

    def _apply_checkbox(self, name: str, value: list) -> None:
        if name == "checked":
            v = _get_ident(value)
            if v:
                self.checkbox_checked = v
        elif name == "unchecked":
            v = _get_ident(value)
            if v:
                self.checkbox_unchecked = v

    def _apply_footnote(self, name: str, value: list) -> None:
        if name == "font-size":
            v = _get_dimension(value)
            if v is not None:
                self.footnote_size = v

    def _apply_hr(self, name: str, value: list) -> None:
        if name == "color":
            c = _get_color(value)
            if c:
                self.hr_color = c
        elif name in ("border-width", "height"):
            v = _get_dimension(value)
            if v is not None:
                self.hr_thickness = v
        elif name == "margin-top":
            v = _get_dimension(value)
            if v is not None:
                self.hr_margin_top = v
        elif name == "margin-bottom":
            v = _get_dimension(value)
            if v is not None:
                self.hr_margin_bottom = v


# ── CSS value extraction helpers ──────────────────────────────────────


def _get_font(tokens: list) -> str | None:
    """Extract font-family, resolving aliases like serif/sans-serif/monospace."""
    # Collect all ident tokens (handles multi-word like "sans-serif")
    idents = []
    for t in tokens:
        if t.type == "ident":
            idents.append(t.value)
    if idents:
        name = " ".join(idents).lower()
        # Try the full name first, then individual parts
        if name in _FONT_ALIASES:
            return _FONT_ALIASES[name]
        first = idents[0].lower()
        if first in _FONT_ALIASES:
            return _FONT_ALIASES[first]
        # Return capitalized as-is (might be a built-in fpdf2 recognizes)
        return idents[0].capitalize()
    return None


def _get_ident(tokens: list) -> str | None:
    for t in tokens:
        if t.type == "ident":
            return t.value
    return None


def _get_number(tokens: list) -> float | None:
    for t in tokens:
        if t.type == "number":
            return t.value
    return None


def _get_dimension(tokens: list) -> float | None:
    for t in tokens:
        if t.type == "dimension":
            if t.unit == "px":
                return t.value * 0.75  # px to pt
            return t.value  # pt or mm
        if t.type == "number":
            return t.value
    return None


def _get_dimensions(tokens: list) -> list[float]:
    """Extract all dimension/number values from a token list."""
    vals: list[float] = []
    for t in tokens:
        if t.type == "dimension":
            if t.unit == "px":
                vals.append(t.value * 0.75)
            else:
                vals.append(t.value)
        elif t.type == "number":
            vals.append(t.value)
    return vals


def _get_color(tokens: list) -> tuple[int, int, int] | None:
    for t in tokens:
        if t.type == "hash":
            return _parse_hex(t.value)
        if t.type == "function" and t.lower_name == "rgb":
            nums = [c.value for c in t.arguments if c.type == "number"]
            if len(nums) >= 3:
                return (int(nums[0]), int(nums[1]), int(nums[2]))
        if t.type == "ident":
            return _resolve_named_color(t.value)
    return None


def _resolve_named_color(name: str) -> tuple[int, int, int] | None:
    """Resolve a CSS named color using matplotlib's CSS4 color database."""
    try:
        from matplotlib.colors import to_rgb
        r, g, b = to_rgb(name.lower())
        return (int(r * 255), int(g * 255), int(b * 255))
    except (ValueError, KeyError):
        return None


def _parse_hex(h: str) -> tuple[int, int, int] | None:
    if len(h) == 3:
        return (int(h[0] * 2, 16), int(h[1] * 2, 16), int(h[2] * 2, 16))
    if len(h) == 6:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    return None


