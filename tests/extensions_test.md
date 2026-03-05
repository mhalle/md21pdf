# Markdown Extensions Test

This document tests all 8 new markdown extension features.

## 1. Strikethrough

This text has ~~strikethrough~~ in the middle.

Here is ~~a longer strikethrough phrase~~ that spans multiple words.

Normal text, ~~struck out~~, and normal again.

## 2. Task Lists

- [ ] Unchecked task
- [x] Completed task
- [ ] Another unchecked task
- [x] Another completed task

Regular list for comparison:
- Normal item 1
- Normal item 2

## 3. Footnotes

This sentence has a footnote[^1]. And here is another one[^note].

Some more text between the footnotes and their definitions.

[^1]: This is the first footnote with a simple explanation.
[^note]: This is a named footnote with more detail.

## 4. Definition Lists

Markdown
:   A lightweight markup language for creating formatted text.

PDF
:   Portable Document Format, a file format for documents.

HTML
:   HyperText Markup Language, the standard for web pages.

## 5. Subscript

Water is H~2~O. Carbon dioxide is CO~2~.

The formula is x~i~ + y~j~ = z~k~.

## 6. Syntax Highlighting

```python
def hello(name: str) -> str:
    """Greet someone by name."""
    # This is a comment
    message = f"Hello, {name}!"
    count = 42
    return message
```

```javascript
function fibonacci(n) {
    // Calculate the nth fibonacci number
    if (n <= 1) return n;
    let a = 0, b = 1;
    for (let i = 2; i <= n; i++) {
        [a, b] = [b, a + b];
    }
    return b;
}
```

```
Plain code block without language tag.
No syntax highlighting here.
```

## 7. HTML Inline Support

This has <sup>superscript</sup> text and <sub>subscript</sub> text.

This text is <u>underlined</u> for emphasis.

This uses <s>HTML strikethrough</s> tags.

This text has a <mark>highlighted section</mark> in it.

Line one.<br>Line two after a break.

## 8. All Features Combined

Here is ~~strikethrough~~ with **bold** and *italic* text, plus a footnote[^combo].

A task list with formatting:
- [x] Write ~~draft~~ final version
- [ ] Add H~2~O formula
- [x] Include `inline code`

[^combo]: This footnote demonstrates combined features.

---

*End of extensions test document.*
