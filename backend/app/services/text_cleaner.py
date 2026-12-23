
import re
import unicodedata


def clean_text(text: str) -> str:
    """
    Clean extracted PDF text while preserving its structure.
    """

    # Normalize Unicode characters
    text = unicodedata.normalize("NFKC", text)

    # Normalize line endings
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Replace non-breaking spaces
    text = text.replace("\u00a0", " ")

    # Remove unnecessary spaces from each line
    lines = [
        line.strip()
        for line in text.split("\n")
    ]

    # Remove consecutive empty lines
    cleaned_lines = []
    previous_line_empty = False

    for line in lines:
        is_empty = not line

        if is_empty and previous_line_empty:
            continue

        cleaned_lines.append(line)
        previous_line_empty = is_empty

    # Reconstruct the text
    cleaned_text = "\n".join(cleaned_lines)

    return cleaned_text.strip()
