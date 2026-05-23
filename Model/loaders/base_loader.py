"""
loaders/base_loader.py
-----------------------
Abstract base class for all document loaders.
Every loader (CSV, PDF, TXT) must implement the load() method.
"""

from abc import ABC, abstractmethod
from langchain_core.documents import Document


class BaseDocumentLoader(ABC):
    """
    All loaders inherit from this. Forces a consistent interface
    so main_pipeline.py can call any loader the same way.
    """

    def __init__(self, file_path: str):
        self.file_path = file_path

    @abstractmethod
    def load(self) -> list[Document]:
        """
        Load the file and return a list of LangChain Document objects.
        Each Document has:
            - page_content (str): the text
            - metadata (dict): source info, row number, page number, etc.
        """
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(file_path='{self.file_path}')"
