from functools import lru_cache
import json
import os

from dotenv import load_dotenv

MODEL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(MODEL_DIR, ".env"))
DEFAULT_QA_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
FALLBACK_QA_MODEL = "llama-3.1-8b-instant"  # has its own separate daily quota

@lru_cache(maxsize=1)
def get_embeddings():
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
    )

def create_retriever(chunks, model):
    from langchain_chroma import Chroma
    from langchain_classic.retrievers.contextual_compression import ContextualCompressionRetriever
    from langchain_classic.retrievers.document_compressors import LLMChainExtractor

    embeddings = get_embeddings()
    vector_store = Chroma.from_documents(chunks, embeddings)
    base_retriever = vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4},
    )

    compressor = LLMChainExtractor.from_llm(model)
    return ContextualCompressionRetriever(
        base_compressor=compressor,
        base_retriever=base_retriever,
    )

def format_docs(retrieved_docs):
    return "\n\n".join(doc.page_content for doc in retrieved_docs)

def get_qa_chain(chunks):
    """
    Creates a RAG QA chain from the given document chunks.
    """
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import PromptTemplate
    from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough
    from models.llm_client import get_chat_model

    if not chunks:
        return None
        
    model = get_chat_model()
    retriever = create_retriever(chunks, model)
    
    prompt = PromptTemplate(
        template="""
        Your first task is to understand the full context and rectify any wrongly transcribed words. Then you have to answer the question based on the provided context. If the answer is not present in the context then you have to say that you don't know. Do not try to answer the question if the answer is not present in the context. Also do not try to make up an answer. Just say that you don't know if the answer is not present in the context.

        Also if the content is not in English then you have to translate it to English first and then answer the question. If the content is in English then you can directly answer the question without translating it.
        You are a helpful assistant.

        Context:
        {context}
        
        Question: {question}
        """,
        input_variables=["context", "question"],
    )
    
    parallel_chain = RunnableParallel(
        {
            "context": retriever | RunnableLambda(format_docs),
            "question": RunnablePassthrough(),
        }
    )
    parser = StrOutputParser()
    return parallel_chain | prompt | model | parser

def run_qa(chunks, question: str) -> str:
    chain = get_qa_chain(chunks)
    if not chain:
        return "No document content available to answer the question."
    return chain.invoke(question)


def _extract_answer_text(raw_answer) -> str:
    """Normalize the 'answer' field regardless of whether the model returned a
    string, a list of strings, or something else entirely."""
    if isinstance(raw_answer, str):
        return raw_answer.strip()
    if isinstance(raw_answer, list):
        return "\n".join(str(item).strip() for item in raw_answer if item)
    if isinstance(raw_answer, dict):
        # e.g. {"text": "..."} — grab the first value
        return str(next(iter(raw_answer.values()), "")).strip()
    return str(raw_answer).strip()


def answer_question(question: str, document_context: str, allow_web_search: bool = True) -> dict:
    """
    Document-first QA. Falls back to DuckDuckGo only when the document
    does not contain enough information.
    Returns a dict with keys: answer, source, search_results.
    Never raises — always returns a graceful message on failure.
    """
    question = question.strip()
    if not question:
        return {"answer": "Please enter a question.", "source": "none", "search_results": []}

    try:
        document_answer = _answer_from_document(question, document_context)
    except Exception as exc:
        document_answer = {"can_answer": False, "answer": ""}

    if document_answer.get("can_answer"):
        answer_text = _extract_answer_text(document_answer.get("answer", ""))
        if answer_text:
            return {"answer": answer_text, "source": "document", "search_results": []}

    if not allow_web_search:
        return {
            "answer": "The content does not contain enough information to answer that question.",
            "source": "document",
            "search_results": [],
        }

    try:
        search_query = _rewrite_query_for_search(question, document_context)
        search_results = duckduckgo_search(search_query)
    except Exception:
        search_results = []

    if not search_results:
        return {
            "answer": "No answer found in the content, and web search did not return useful results.",
            "source": "none",
            "search_results": [],
        }

    try:
        web_answer = _answer_from_search(question, search_results)
    except Exception:
        web_answer = ""

    return {
        "answer": web_answer.strip() if web_answer.strip() else "No sufficient information found to answer confidently.",
        "source": "web",
        "search_results": search_results,
    }


def _get_groq_client():
    from groq import Groq

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not set.")
    return Groq(api_key=api_key)


def _answer_from_document(question: str, document_context: str) -> dict:
    client = _get_groq_client()
    def _call(model_name, ctx_chars: int = 24000):
        response = client.chat.completions.create(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a precise document Q&A assistant. "
                        "Answer the user's question using ONLY the information in the provided document context. "
                        "\n\nRULES:"
                        "\n1. Return ONLY valid JSON with exactly two keys: \"can_answer\" (boolean) and \"answer\" (string)."
                        "\n2. The \"answer\" field MUST be a single STRING — never a list, never an array."
                        "\n3. Write a well-structured, human-readable answer using complete sentences."
                        "\n4. If the question asks about multiple topics or 'positive/negative things', format the answer as clear bullet points like: '• Topic: explanation here.'"
                        "\n5. Each bullet point MUST have a brief explanation — do NOT just list keywords or topic names."
                        "\n6. Set can_answer to false ONLY if the context truly has no relevant information."
                        "\n7. NEVER set can_answer to true and return an empty or keyword-only answer."
                        "\n\nExample of a BAD answer (NEVER do this): \"AI, robots, nuclear weapons, DEI\""
                        "\nExample of a GOOD answer: \"• Artificial Intelligence: The speaker discussed how AI is advancing rapidly and the ethical guardrails needed to ensure safe deployment. • Robots: Boston Dynamics robots were praised for their agility, though concerns about weaponization were raised.\""
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"QUESTION:\n{question}\n\n"
                        f"DOCUMENT CONTEXT:\n{document_context[:ctx_chars]}"
                    ),
                },
            ],
            temperature=0.1,
            max_tokens=1200,
            response_format={"type": "json_object"},
        )

        return _safe_json(response.choices[0].message.content or "{}")

    try:
        return _call(DEFAULT_QA_MODEL, ctx_chars=24000)
    except Exception as e:
        if "429" in str(e) and ("tokens per day" in str(e).lower() or "tpd" in str(e).lower()):
            # llama-3.1-8b-instant has only 6,000 TPM — cap context to ~3,000 tokens (12,000 chars)
            return _call(FALLBACK_QA_MODEL, ctx_chars=12000)
        raise


def _rewrite_query_for_search(question: str, document_context: str) -> str:
    """
    Rewrites a context-dependent question (e.g. 'who will get benefitted?') into a 
    standalone web search query using the document context.
    """
    client = _get_groq_client()
    response = client.chat.completions.create(
        model=DEFAULT_QA_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a search query generator. Rewrite the user's question into a "
                    "standalone web search query using the provided document context to add "
                    "missing keywords (like names, products, or topics). Return ONLY the "
                    "rewritten search query text, no quotes or conversational filler."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Document Context:\n{document_context[:3000]}\n\n"
                    f"User Question: {question}\n\nRewritten Search Query:"
                ),
            },
        ],
        temperature=0.1,
        max_tokens=60,
    )
    rewritten = response.choices[0].message.content or question
    return rewritten.strip().strip('"').strip("'")


def _answer_from_search(question: str, search_results: list[dict]) -> str:
    client = _get_groq_client()
    search_context = "\n\n".join(
        f"Title: {item.get('title', '')}\nURL: {item.get('href', '')}\nSnippet: {item.get('body', '')}"
        for item in search_results
    )
    response = client.chat.completions.create(
        model=DEFAULT_QA_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Answer from the web search snippets only. Be concise. If the snippets "
                    "are insufficient, say that there is not enough information."
                ),
            },
            {
                "role": "user",
                "content": f"QUESTION:\n{question}\n\nSEARCH RESULTS:\n{search_context}",
            },
        ],
        temperature=0.1,
        max_tokens=900,
    )
    return response.choices[0].message.content or ""


def duckduckgo_search(query: str, max_results: int = 5) -> list[dict]:
    try:
        from ddgs import DDGS
    except ImportError:
        try:
            from duckduckgo_search import DDGS
        except ImportError:
            return []

    results = []
    with DDGS() as ddgs:
        for item in ddgs.text(query, max_results=max_results):
            results.append({
                "title": item.get("title", ""),
                "href": item.get("href", "") or item.get("url", ""),
                "body": item.get("body", ""),
            })
    return results


def _safe_json(text: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {"can_answer": False, "answer": ""}
    return data if isinstance(data, dict) else {"can_answer": False, "answer": ""}
