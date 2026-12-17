from __future__ import annotations


def color_text(text: str, color: str = "white") -> str:
    colors = {
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "magenta": "\033[35m",
        "cyan": "\033[36m",
        "white": "\033[37m",
        "reset": "\033[0m",
    }
    return f"{colors.get(color, colors['white'])}{text}{colors['reset']}"


def format_report_header(title: str) -> str:
    return f"\n{'=' * 80}\n{title}\n{'=' * 80}\n"
