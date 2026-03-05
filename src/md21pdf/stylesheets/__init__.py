"""Bundled stylesheets for md21pdf.

Usage:
    from md21pdf.stylesheets import get_stylesheet, list_stylesheets

    path = get_stylesheet("fancy")
    style = Style.from_css(path)
"""

from importlib.resources import files


def get_stylesheet(name: str) -> str:
    """Return the filesystem path to a bundled stylesheet by name.

    Args:
        name: Stylesheet name (with or without .css extension).

    Returns:
        Path to the CSS file as a string.

    Raises:
        FileNotFoundError: If the stylesheet does not exist.
    """
    if not name.endswith(".css"):
        name = f"{name}.css"
    resource = files("md21pdf.stylesheets") / name
    path = str(resource)
    # Verify it exists (works for both installed and editable installs)
    if not resource.is_file():
        available = list_stylesheets()
        raise FileNotFoundError(
            f"Stylesheet '{name}' not found. Available: {', '.join(available)}"
        )
    return path


def list_stylesheets() -> list[str]:
    """Return names of all bundled stylesheets (without .css extension)."""
    pkg = files("md21pdf.stylesheets")
    return sorted(
        p.name.removesuffix(".css")
        for p in pkg.iterdir()
        if p.name.endswith(".css")
    )
