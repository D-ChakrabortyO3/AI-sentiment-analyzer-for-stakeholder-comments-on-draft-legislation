"""
loaders/__init__.py
-------------------
Exposes a single get_loader() factory function.
main_pipeline.py calls this — no need to import individual loaders directly.
"""

import os
from langchain_core.documents import Document
from Model.loaders.csv_loader import StakeholderCSVLoader
from Model.loaders.pdf_loader import StakeholderPDFLoader
from Model.loaders.text_loader import StakeholderTextLoader
from Model.loaders.base_loader import BaseDocumentLoader


def get_loader(file_path: str, source_column: str | None = None) -> BaseDocumentLoader:
    """
    Factory function: returns the correct loader based on file extension.

    Args:
        file_path (str): Path to the uploaded file.
        source_column (str | None): For CSV only — the column with comment text.

    Returns:
        A loader instance with a .load() method.

    Raises:
        ValueError: If the file extension is not supported.
    """
    ext = os.path.splitext(file_path)[-1].lower()

    if ext == ".csv":
        return StakeholderCSVLoader(file_path, source_column=source_column)
    elif ext == ".pdf":
        return StakeholderPDFLoader(file_path)
    elif ext == ".txt":
        return StakeholderTextLoader(file_path)
    elif file_path.startswith("http://") or file_path.startswith("https://"):
        from loaders.youtube_loader import StakeholderYouTubeLoader
        return StakeholderYouTubeLoader(file_path)
    else:
        raise ValueError(
            f"Unsupported file type or invalid URL: '{ext}'. Supported types: .csv, .pdf, .txt, or a valid YouTube URL."
        )
