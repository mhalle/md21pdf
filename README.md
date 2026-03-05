# md21pdf

A Markdown-to-PDF converter with CSS-based styling. Produces clean, styled PDFs from standard Markdown with support for tables, math, syntax highlighting, footnotes, task lists, and more.

## Installation

```bash
pip install md21pdf
```

Or for development:

```bash
git clone <repo-url>
cd md21pdf
pip install -e .
```

## Quick Start

```bash
# Basic conversion (outputs same name with .pdf extension)
md21pdf document.md

# Specify output path
md21pdf document.md -o output.pdf

# Use a bundled style
md21pdf document.md --style github

# Fixed page size with table of contents
md21pdf document.md --page-size Letter --toc
```

## Python API

```python
import md21pdf

# Basic conversion
md21pdf.convert("document.md")

# With output path and bundled style
md21pdf.convert("document.md", "output.pdf", style="github")

# With page size and table of contents
md21pdf.convert("document.md", "output.pdf", style="academic", page_size="Letter", toc=True)

# With inline CSS overrides
md21pdf.convert("document.md", "output.pdf",
                style="github",
                css="h1 { text-align: center; text-transform: uppercase; }")

# Scale all fonts
md21pdf.convert("document.md", "output.pdf", scale=0.9)
```

**`md21pdf.convert()`** parameters:

| Parameter | Type | Description |
|-----------|------|-------------|
| `input_path` | `str \| Path` | Path to the input .md file |
| `output_path` | `str \| Path \| None` | Output PDF path (default: input with .pdf extension) |
| `style` | `str \| None` | Bundled style name or path to a CSS file |
| `css` | `str \| None` | Inline CSS string for additional overrides |
| `page_size` | `str \| None` | `"Letter"` or `"A4"` (default: continuous page) |
| `toc` | `bool` | Generate a Table of Contents |
| `scale` | `float \| None` | Font scale factor (e.g. 0.9 for 90%) |

Returns the `Path` to the created PDF.

## CLI Reference

```
md21pdf [OPTIONS] [INPUT_FILE]
```

| Option | Description |
|--------|-------------|
| `-o, --output PATH` | Output PDF path (default: input with .pdf extension) |
| `-d, --output-dir PATH` | Output directory (creates if needed) |
| `--batch` | Convert all .md files in a directory |
| `--style TEXT` | CSS file path or bundled style name |
| `--page-size [Letter\|A4]` | Fixed page size (default: single continuous page) |
| `--font-size FLOAT` | Body font size in pt |
| `--margin FLOAT` | Uniform margin in mm |
| `--scale FLOAT` | Font scale factor (e.g. 0.9 for 90%) |
| `--toc` | Generate a Table of Contents |
| `--list-styles` | List available bundled stylesheets |

### Batch Mode

Convert all Markdown files in a directory at once:

```bash
# Convert all .md files in docs/, output PDFs alongside originals
md21pdf --batch docs/

# Output all PDFs to a specific directory
md21pdf --batch docs/ -d output/

# Batch with styling options
md21pdf --batch docs/ -d output/ --style academic --page-size Letter
```

### Page Modes

By default, md21pdf produces a single continuous page sized to fit the content (ideal for scrollable viewing). Use `--page-size` for paginated output:

```bash
md21pdf document.md --page-size Letter   # US Letter (8.5 x 11)
md21pdf document.md --page-size A4       # ISO A4
```

## Bundled Stylesheets

Use `--list-styles` to see available styles. Each is designed to match a well-known rendering style:

| Style | Description |
|-------|-------------|
| `github` | GitHub README/issues style. Helvetica 11pt, blue links, bordered h1/h2 |
| `medium` | Medium article style. Generous spacing, serif headings, green links |
| `academic` | LaTeX/academic paper style. Times 12pt, Letter size, black links |
| `notion` | Notion document style. Clean Helvetica, warm grays, custom checkboxes |
| `minimal` | Clean modern minimal. Subtle code borders, soft yellow highlights |
| `readthedocs` | Technical documentation. Blue headings, compact body text |
| `compact` | Tighter layout. 9.5pt, reduced spacing, smaller headings |
| `compact-color` | Very dense colored layout. 8pt, minimal margins |
| `fancy` | Decorative serif style. Warm colors, ornamental borders |
| `serif-dense` | Dense Times layout. Minimal spacing |

```bash
md21pdf document.md --style github
md21pdf document.md --style academic --page-size Letter --toc
```

## CSS Styling

md21pdf uses a subset of CSS for styling. Create a `.css` file and pass it with `--style`. Properties not specified fall back to sensible defaults.

### Page Settings

```css
@page {
    size: Letter;              /* Letter or A4 */
    margin: 20mm;              /* uniform, or 2/3/4-value shorthand */
    margin: 20mm 15mm;         /* top/bottom left/right */
    margin: 10mm 15mm 20mm 15mm; /* top right bottom left */
    background-color: #f5f0e8; /* page background (or 'none') */
    scale: 0.9;                /* font scale factor */
}
```

### Body Text

```css
body {
    font-family: Helvetica;    /* Helvetica, Times, or Courier */
    font-size: 11pt;
    line-height: 1.4;          /* multiplier on font size */
    color: #1e1e1e;            /* hex, rgb(), or named colors */
}
```

Named colors use matplotlib's CSS4 color database (e.g. `steelblue`, `firebrick`, `darkred`).

### Headings

Each heading level (h1-h6) can be styled independently:

```css
h1 {
    font-size: 22pt;
    color: #333333;
    text-align: center;           /* left, center, or right */
    text-transform: uppercase;    /* uppercase, lowercase, capitalize, none */
    border-bottom-width: 0.3mm;
    border-bottom-color: #cccccc;
    margin-top: 8mm;
    margin-bottom: 2mm;
}
```

Comma-separated selectors work for shared properties:

```css
h1, h2, h3 { color: #2980b9; }
h4, h5, h6 { margin-top: 3mm; margin-bottom: 0.5mm; }
```

### Paragraphs

```css
p {
    margin-bottom: 4mm;    /* spacing between paragraphs */
}
```

### Code Blocks

```css
code, pre {
    font-family: monospace;       /* maps to Courier */
    font-size: 9pt;
    background-color: #f0f0f0;    /* or 'none'/'transparent' to disable */
    border-color: #cccccc;
    border-width: 0.3mm;
    padding: 3mm;
    margin-top: 4mm;
    margin-bottom: 4mm;
}
```

Fenced code blocks with a language identifier get syntax highlighting via Pygments:

````markdown
```python
def hello():
    print("world")
```
````

### Blockquotes

```css
blockquote {
    color: #666666;               /* text color */
    border-left-color: #cccccc;   /* bar color */
    border-left-width: 1.5mm;     /* bar thickness */
    padding-left: 10mm;           /* indent from left margin */
    margin-top: 4mm;
    margin-bottom: 4mm;
}
```

### Lists

```css
ul {
    padding-left: 7mm;
    list-style-type: disc;    /* disc, circle, square, dash, none */
    margin-top: 3mm;
    margin-bottom: 3mm;
}

ol {
    padding-left: 7mm;
    list-style-type: decimal; /* decimal, lower-alpha, upper-alpha, lower-roman, upper-roman */
    margin-top: 3mm;
    margin-bottom: 3mm;
}
```

### Links

```css
a { color: #0066cc; }
```

### Horizontal Rules

```css
hr {
    color: #cccccc;
    height: 0.5mm;
    margin-top: 5mm;
    margin-bottom: 5mm;
}
```

### Highlights

```css
mark {
    background-color: #fff3cd;   /* ==highlighted text== */
}
```

### Underline and Strikethrough

```css
u {
    color: #cc5500;      /* underline color (default: text color) */
    width: 0.25mm;       /* underline thickness */
}

s {
    color: #cc0000;      /* strikethrough color (default: text color) */
    width: 0.3mm;        /* strikethrough thickness */
}
```

### Definition Lists

```css
dd {
    padding-left: 12mm;  /* definition indent */
}
```

Terms are rendered bold automatically.

### Footnotes

```css
footnote {
    font-size: 8pt;      /* 0 or omit for auto (85% of body) */
}
```

### Task List Checkboxes

```css
checkbox {
    checked: check;       /* check, cross, square, disc, star */
    unchecked: square-open; /* square-open, circle, diamond-open, dash */
}
```

## Supported Markdown Features

- **Standard Markdown**: headings, paragraphs, bold, italic, links, images, code (inline and fenced), blockquotes, ordered/unordered lists, horizontal rules
- **Tables**: pipe tables with column alignment
- **Syntax highlighting**: fenced code blocks with language tags (via Pygments)
- **Math**: inline `$...$` and display `$$...$$` LaTeX math
- **Footnotes**: `[^1]` reference style
- **Task lists**: `- [x]` / `- [ ]` checkboxes
- **Definition lists**: term/definition pairs
- **Strikethrough**: `~~text~~`
- **Subscript/Superscript**: `<sub>` and `<sup>` tags
- **Underline**: `<u>text</u>`
- **Highlight/Mark**: `==text==` (if supported by parser) or `<mark>text</mark>`
- **Table of Contents**: auto-generated with `--toc`

## Examples

### Minimal custom style

```css
/* warm-paper.css */
@page {
    background-color: #faf8f5;
    margin: 25mm;
}

body {
    font-family: Times;
    font-size: 12pt;
    line-height: 1.5;
    color: #333333;
}

h1 {
    text-align: center;
    text-transform: uppercase;
    font-size: 18pt;
    border-bottom-width: 0.3mm;
    border-bottom-color: #999999;
}

code, pre {
    background-color: none;
    border-color: #cccccc;
    border-width: 0.3mm;
}
```

```bash
md21pdf paper.md --style warm-paper.css --page-size Letter --toc
```

### Scale everything down for dense output

```css
@page {
    scale: 0.85;
    margin: 12mm;
}
```

Or from the command line:

```bash
md21pdf document.md --scale 0.85 --margin 12
```
