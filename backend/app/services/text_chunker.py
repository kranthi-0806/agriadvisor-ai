
import re


# Recognize numbered document headings, not numeric table values.
HEADING_PATTERN = re.compile(
    r"^\s*(?:[1-9]|1[01])(?:\.\d+)*\.?\s+[A-Z][A-Za-z0-9 ,&()/-]*\s*$"
)


def detect_sections(pages: list[dict]) -> list[dict]:
    """
    Combine pages and detect numbered sections.
    Preserve the page number associated with each line.
    """

    sections = []

    current_heading = "Introduction"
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

            if HEADING_PATTERN.match(line):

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
