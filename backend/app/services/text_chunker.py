
import re


# Numbered headings:
# 1 Introduction
# 1. Introduction
# 1.1 Disease Symptoms
# Section 1: Introduction
NUMBERED_HEADING_PATTERN = re.compile(
    r"^\s*(?:(?:section|chapter)\s+)?"
    r"\d{1,2}(?:\.\d+)*[.)]?\s*[:\-–]?\s+"
    r"[A-Za-z][A-Za-z0-9 ,&()/'\-–:]*\s*$",
    re.IGNORECASE
)

# Explicit section or chapter headings:
# Section: Introduction
# Chapter: Disease Management
EXPLICIT_HEADING_PATTERN = re.compile(
    r"^\s*(?:section|chapter)\s*[:\-–]\s*"
    r"[A-Za-z][A-Za-z0-9 ,&()/'\-–:]*\s*$",
    re.IGNORECASE
)

# Uppercase headings:
# INTRODUCTION
# DISEASE MANAGEMENT
UPPERCASE_HEADING_PATTERN = re.compile(
    r"^[A-Z][A-Z0-9 ,&()/'\-–:]{2,79}$"
)


def is_heading(line: str) -> bool:
    """Check whether a line is likely to be a document heading."""

    line = line.strip()

    if not line or len(line) > 100:
        return False

    if NUMBERED_HEADING_PATTERN.match(line):
        return True

    if EXPLICIT_HEADING_PATTERN.match(line):
        return True

    if UPPERCASE_HEADING_PATTERN.match(line):
        return True

    return False


def detect_sections(pages: list[dict]) -> list[dict]:
    """
    Detect sections using multiple heading formats.
    Preserve the page number associated with each line.
    """

    sections = []

    current_heading = "Document Content"
    current_lines = []

    def save_section():
        if current_lines:
            sections.append({
                "section": current_heading,
                "lines": current_lines.copy()
            })

    for page in pages:

        page_number = page["page_number"]

        for line in page["text"].split("\n"):

            line = line.strip()

            if not line:
                continue

            if is_heading(line):

                save_section()

                current_heading = line
                current_lines = []

            else:
                current_lines.append({
                    "page_number": page_number,
                    "text": line
                })

    save_section()

    return sections


def split_into_chunks(
    section: dict,
    chunk_size: int = 600,
    overlap: int = 100
) -> list[dict]:
    """
    Split section content into overlapping chunks.
    Preserve page metadata for each chunk.
    """

    if chunk_size <= 0 or overlap < 0:
        raise ValueError("Invalid chunk size or overlap.")

    if overlap >= chunk_size:
        raise ValueError("Overlap must be smaller than chunk size.")

    words = []

    for line in section["lines"]:

        for word in line["text"].split():
            words.append({
                "word": word,
                "page_number": line["page_number"]
            })

    chunks = []
    start = 0

    while start < len(words):

        end = min(start + chunk_size, len(words))

        selected_words = words[start:end]

        chunk_text = " ".join(
            item["word"] for item in selected_words
        )

        page_numbers = sorted(set(
            item["page_number"] for item in selected_words
        ))

        chunks.append({
            "section": section["section"],
            "text": chunk_text,
            "page_numbers": page_numbers,
            "word_count": len(selected_words)
        })

        if end == len(words):
            break

        start = end - overlap

    return chunks
