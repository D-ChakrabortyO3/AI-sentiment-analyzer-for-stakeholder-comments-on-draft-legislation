from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from loaders import get_loader
from utils.text_utils import clean_documents, normalize_pipeline

def adaptive_chunk_settings(total_chars: int) -> tuple[int, int]:
    if total_chars <= 3_500:
        return 4_000, 0
    if total_chars <= 15_000:
        return 2_200, 250
    if total_chars <= 60_000:
        return 3_000, 350
    return 3_800, 450


def adaptive_split_documents(documents: list[Document]) -> list[Document]:
    total_chars = sum(len(doc.page_content) for doc in documents)
    chunk_size, chunk_overlap = adaptive_chunk_settings(total_chars)

    if total_chars <= chunk_size:
        return documents

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "? ", "! ", "; ", ", ", " ", ""],
    )
    return splitter.split_documents(documents)


def load_and_split_documents(source: str, source_column: str | None = None) -> list[Document]:
    loader = get_loader(source, source_column=source_column)
    raw_documents = loader.load()
    cleaned_documents = clean_documents(raw_documents)
    chunks = adaptive_split_documents(cleaned_documents)

    cleaned_chunks = []
    for chunk in chunks:
        text = normalize_pipeline(chunk.page_content)
        if text:
            chunk.page_content = text
            cleaned_chunks.append(chunk)

    return cleaned_chunks
