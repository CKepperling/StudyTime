"""Builds the PDF for one flashcard set - US-005 / ADR-0005.

AI disclosure: written with help from Claude (Anthropic), then reviewed
and tested by Ryan Cochling.

Kept apart from the API route so the layout can be tested without HTTP.
"""

import re
import unicodedata
from pathlib import Path

from fpdf import FPDF

from app.models.flashcard_set import FlashcardSet

# DejaVu Sans is bundled (see fonts/LICENSE.txt) because fpdf2's built-in
# fonts only cover Latin-1: accents, Greek letters and math symbols would
# crash the build or come out wrong (acceptance criterion 3).
FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"


def set_pdf_filename(set_name: str) -> str:
    """"Biology Exam 1" -> "biology-exam-1.pdf" (acceptance criterion 4).

    Lowercase letters, numbers and dashes only, so the name is always
    safe inside the Content-Disposition header.
    """
    # NFKD splits "é" into "e" plus an accent mark, so dropping the
    # non-ASCII part keeps "Café" readable as "cafe".
    ascii_name = (
        unicodedata.normalize("NFKD", set_name).encode("ascii", "ignore").decode()
    )
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")
    return f"{slug or 'flashcard-set'}.pdf"


def build_set_pdf(flashcard_set: FlashcardSet) -> bytes:
    """Return the PDF bytes: the set's name as a title, then every card."""
    pdf = FPDF(format="letter")
    pdf.set_title(flashcard_set.name)
    pdf.set_margins(left=20, top=20, right=20)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_font("DejaVu", "", str(FONT_DIR / "DejaVuSans.ttf"))
    pdf.add_font("DejaVu", "B", str(FONT_DIR / "DejaVuSans-Bold.ttf"))
    pdf.add_page()

    pdf.set_font("DejaVu", "B", 18)
    pdf.multi_cell(0, 9, flashcard_set.name, align="L", new_x="LMARGIN", new_y="NEXT")

    cards = flashcard_set.flashcards
    pdf.set_font("DejaVu", "", 10)
    pdf.set_text_color(110, 110, 110)
    if not cards:
        # Criterion 5: an empty set still downloads, and says so.
        pdf.ln(2)
        pdf.multi_cell(0, 6, "This set is empty.", align="L", new_x="LMARGIN", new_y="NEXT")
        return bytes(pdf.output())

    count = "1 card" if len(cards) == 1 else f"{len(cards)} cards"
    pdf.multi_cell(0, 6, count, align="L", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0, 0, 0)
    pdf.ln(4)

    for number, card in enumerate(cards, start=1):
        # multi_cell wraps long text onto new lines instead of cutting it
        # off (criterion 3), and starts a new page when one fills up.
        pdf.set_font("DejaVu", "B", 12)
        pdf.multi_cell(0, 7, f"{number}. {card.front}", align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("DejaVu", "", 11)
        pdf.multi_cell(0, 6, card.back, align="L", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)
        pdf.set_draw_color(200, 200, 200)
        pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
        pdf.ln(4)

    return bytes(pdf.output())
