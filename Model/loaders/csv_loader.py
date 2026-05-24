"""
loaders/csv_loader.py
----------------------
Loads CSV files using LangChain's CSVLoader.
Each row becomes one LangChain Document object.

Official docs pattern:
    CSVLoader(file_path=..., source_column=...)
    source_column → the column that contains the actual comment/feedback text.

From your langchain/8.Document_Loader/csv_loader.py — same import, extended.
"""

from langchain_core.documents import Document
from Model.loaders.base_loader import BaseDocumentLoader


# Encodings to try in order — covers: UTF-8 BOM (Excel), plain UTF-8,
# Western European (Latin-1/ISO-8859-1), Windows ANSI (CP1252)
_ENCODINGS_TO_TRY = ["utf-8-sig", "utf-8", "latin-1", "cp1252"]


class StakeholderCSVLoader(BaseDocumentLoader):
    """
    Loads a stakeholder feedback CSV file.
    Auto-detects encoding — works with UTF-8, Excel exports, Windows ANSI, etc.

    Args:
        file_path (str): Path to the CSV file.
        source_column (str): Column name containing the feedback/comment text.
                             Defaults to None → LangChain uses all columns as content.
        encoding (str | None): Force a specific encoding. If None (default),
                               auto-detection is used (tries multiple encodings).
    """

    def __init__(
        self,
        file_path: str,
        source_column: str | None = None,
        encoding: str | None = None,
    ):
        super().__init__(file_path)
        self.source_column = source_column
        self.forced_encoding = encoding  # None = auto-detect

    def load(self) -> list[Document]:
        """
        Load CSV and return one Document per row.

        IMPORTANT: LangChain's CSVLoader puts ALL columns into page_content when
        source_column is set — it only uses source_column for metadata["source"].
        We use pandas here so page_content contains ONLY the specified column's text,
        keeping keyword/sentiment/summary analysis clean.
        """
        import pandas as pd

        encodings = [self.forced_encoding] if self.forced_encoding else _ENCODINGS_TO_TRY
        last_error = None
        df = None

        # Try multiple encodings to load the CSV
        for enc in encodings:
            try:
                df = pd.read_csv(self.file_path, encoding=enc, dtype=str)
                break
            except UnicodeDecodeError as e:
                last_error = e
                continue
            except Exception as e:
                raise e

        if df is None:
            raise ValueError(
                f"Could not decode CSV with any of {encodings}. "
                f"Last error: {last_error}. "
                f"Try saving the file as UTF-8 from Excel (File -> Save As -> CSV UTF-8)."
            )

        # Fill NaN with empty string
        df = df.fillna("")

        docs = []

        if self.source_column and self.source_column in df.columns:
            # Clean column extraction — page_content is ONLY the specified column
            for i, row in df.iterrows():
                text = str(row[self.source_column]).strip()
                if not text:
                    continue
                metadata = {
                    "source": self.file_path,
                    "row": i,
                    "source_column": self.source_column,
                }
                # Add other columns as metadata for reference
                for col in df.columns:
                    if col != self.source_column:
                        metadata[col] = str(row[col])
                docs.append(Document(page_content=text, metadata=metadata))

        else:
            # No source_column specified — concatenate all columns (LangChain default style)
            if self.source_column and self.source_column not in df.columns:
                available = ", ".join(df.columns.tolist())
                raise ValueError(
                    f"Column '{self.source_column}' not found in CSV. "
                    f"Available columns: {available}"
                )
            for i, row in df.iterrows():
                content = "\n".join(
                    f"{col}: {val}" for col, val in row.items() if str(val).strip()
                )
                docs.append(Document(
                    page_content=content,
                    metadata={"source": self.file_path, "row": i}
                ))

        return docs



