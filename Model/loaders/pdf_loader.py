"""
loaders/pdf_loader.py
----------------------
Loads PDF files using LangChain's PyPDFLoader.

Features:
- Multi-page PDF support
- Automatic OCR fallback for scanned/image PDFs
- Returns one LangChain Document per page
"""

from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from Model.loaders.base_loader import BaseDocumentLoader

from pdf2image import convert_from_path
import pytesseract


class StakeholderPDFLoader(BaseDocumentLoader):
    """
    Loads a PDF file page-by-page.
    Supports both:
    - Selectable text PDFs
    - Scanned/image PDFs using OCR
    """

    def load(self) -> list[Document]:

        # Try normal PDF extraction first
        try:
            loader = PyPDFLoader(self.file_path)
            docs = loader.load()

            # Keep only non-empty pages
            non_empty = [
                d for d in docs
                if d.page_content.strip()
            ]

            # If text exists, return immediately
            if non_empty:
                return non_empty

        except Exception:
            pass

        # OCR fallback for scanned PDFs
        try:

            images = convert_from_path(self.file_path)

            ocr_docs = []

            for i, image in enumerate(images):

                text = pytesseract.image_to_string(image)

                if text.strip():

                    ocr_docs.append(
                        Document(
                            page_content=text,
                            metadata={
                                "source": self.file_path,
                                "page": i + 1,
                                "loader": "OCR"
                            }
                        )
                    )

            if not ocr_docs:
                raise ValueError(
                    "OCR could not extract readable text from this PDF."
                )

            return ocr_docs

        except Exception as e:

            raise ValueError(
                f"Failed to process PDF. OCR Error: {str(e)}"
            )