import os
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_groq import ChatGroq
from langchain_chroma import Chroma
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

ANSWER_HEADER_PREFIXES = (
    "**Answer (with citations):**",
    "Answer (with citations):",
    "**Answer (with citations)**:",
    "Answer (with citations)",
)


def clean_answer(text: str) -> str:
    cleaned = (text or "").strip()
    lowered = cleaned.lower()
    for prefix in ANSWER_HEADER_PREFIXES:
        if lowered.startswith(prefix.lower()):
            cleaned = cleaned[len(prefix):].lstrip(" :*\n")
            break
    return cleaned.strip()


def dedupe_sources(sources: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for source in sources:
        key = (source.get("file"), source.get("page"))
        if key in seen:
            continue
        seen.add(key)
        unique.append(source)
    return unique


def get_rag_chain(persist_dir="./chroma_db", collection_name="docs"):
    embeddings = GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001",
        google_api_key=os.getenv("GEMINI_API_KEY")
    )

    vectorstore = Chroma(
        persist_directory=persist_dir,
        embedding_function=embeddings,
        collection_name=collection_name
    )

    llm = ChatGroq(
        model="openai/gpt-oss-20b",
        api_key=os.getenv("GROQ_API_KEY")
    )

    prompt = ChatPromptTemplate.from_template("""
You are a helpful assistant. Answer the question based ONLY on the provided context.
If the context does not contain the answer, say exactly: "I don't know based on the provided documents."
Always cite the source file and page number for every claim.

Context:
{context}

Question: {question}
""")

    def ask_question(question: str):
        # Retrieve top 4 relevant chunks WITH similarity scores
        docs_with_scores = vectorstore.similarity_search_with_score(question, k=4)

        # Filter out low-relevance results (threshold: distance < 0.8)
        relevant = [
            (doc, score) for doc, score in docs_with_scores if score < 0.8
        ]

        if not relevant:
            return {
                "answer": "I don't know based on the provided documents.",
                "sources": []
            }

        # Build context string with source metadata injected
        context_parts = []
        sources = []
        for doc, _score in relevant:
            src = doc.metadata.get("source", "unknown")
            page = doc.metadata.get("page", "?")
            context_parts.append(f"[Source: {src}, page {page}]\n{doc.page_content}")
            sources.append({"file": src, "page": page})

        context = "\n\n---\n\n".join(context_parts)

        # Invoke LLM
        chain = prompt | llm
        result = chain.invoke({"context": context, "question": question})

        return {
            "answer": clean_answer(result.content),
            "sources": dedupe_sources(sources)
        }

    return ask_question
