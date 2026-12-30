import sys
from functools import lru_cache

from pypdf import PdfReader
from sentence_transformers import SentenceTransformer


def extract_pages(source):
    """Return a list of page texts. Index 0 is page 1."""
    reader = PdfReader(source)
    pages = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(text.replace("\x00", "").strip())

    if not any(pages):
        raise ValueError("This PDF has no readable text. It may be a scan.")
    return pages


def chunk_pages(pages, size=800, overlap=150):
    """Return (page_number, text) pairs. A chunk never crosses a page."""
    chunks = []
    step = size - overlap
    for number, text in enumerate(pages, start=1):
        for start in range(0, len(text), step):
            piece = text[start:start + size].strip()
            if piece:
                chunks.append((number, piece))
            if start + size >= len(text):
                break
    return chunks


@lru_cache
def get_model():
    return SentenceTransformer("all-MiniLM-L6-v2")


def embed(texts):
    return get_model().encode(texts)


if __name__ == "__main__":
    path, number = sys.argv[1], int(sys.argv[2])
    pages = extract_pages(path)
    print(f"{len(pages)} pages. Page {number}:\n")
    print(pages[number - 1])