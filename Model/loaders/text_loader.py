"""
loaders/text_loader.py
-----------------------
Loads plain text (.txt) files using LangChain's TextLoader.
Auto-detects encoding — works with UTF-8, Latin-1, Windows ANSI, etc.
"""

from langchain_community.document_loaders import TextLoader
from langchain_core.documents import Document
from Model.loaders.base_loader import BaseDocumentLoader

_ENCODINGS_TO_TRY = ["utf-8-sig", "utf-8", "latin-1", "cp1252"]


class StakeholderTextLoader(BaseDocumentLoader):
    """
    Loads a .txt file as a single Document.
    Auto-detects encoding. The text_splitter.py will handle chunking if the file is large.
    """

    def __init__(self, file_path: str, encoding: str | None = None):
        super().__init__(file_path)
        self.forced_encoding = encoding

    def load(self) -> list[Document]:
        """
        Load the entire .txt file as one Document.
        Tries multiple encodings if none is forced.
        """
        encodings = [self.forced_encoding] if self.forced_encoding else _ENCODINGS_TO_TRY
        last_error = None

        for enc in encodings:
            try:
                loader = TextLoader(self.file_path, encoding=enc, autodetect_encoding=False)
                return loader.load()
            except UnicodeDecodeError as e:
                last_error = e
                continue
            except Exception as e:
                raise e

        raise ValueError(
            f"Could not decode TXT file with any of {encodings}. "
            f"Last error: {last_error}."
        )

