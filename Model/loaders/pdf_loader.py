"""
loaders/pdf_loader.py
----------------------
Loads PDF files using LangChain's PyPDFLoader.
Each page becomes one LangChain Document object.

Handles:
- Multi-page research papers
- PDFs with mixed content (text + images)
- Warns clearly on scanned/image-only PDFs (PyPDF cannot OCR)
"""

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from Model.loaders.base_loader import BaseDocumentLoader


class StakeholderPDFLoader(BaseDocumentLoader):
    """
    Loads a PDF file page-by-page.
    Each page becomes a Document with metadata: source, page number.
    """

    def load(self) -> list[Document]:
        """
        Load PDF and return one Document per page.
        Filters out completely empty pages.
        Raises a clear error if the PDF appears to be image-only (scanned).
        """
        loader = PyPDFLoader(self.file_path)
        docs = loader.load()

        # Filter pages with no extractable text
        non_empty = [d for d in docs if d.page_content.strip()]

        # Detect scanned PDFs — all pages are empty
        if docs and not non_empty:
            raise ValueError(
                "This PDF appears to be a scanned/image-based document. "
                "PyPDFLoader cannot extract text from image PDFs. "
                "Please use a PDF with selectable text, or run OCR on it first "
                "(e.g., using Adobe Acrobat or an online OCR tool)."
            )

        return non_empty

