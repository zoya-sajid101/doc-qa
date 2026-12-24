import os
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

DEFAULT_PDF = "data/dummy.pdf"
DEFAULT_PERSIST_DIR = "./chroma_db"
DEFAULT_COLLECTION = "docs"


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(
        model="gemini-embedding-001",
        google_api_key=os.getenv("GEMINI_API_KEY")
    )


def chroma_document_count(
    persist_dir: str = DEFAULT_PERSIST_DIR,
    collection_name: str = DEFAULT_COLLECTION,
) -> int:
    if not os.path.isdir(persist_dir):
        return 0

    vectorstore = Chroma(
        persist_directory=persist_dir,
        embedding_function=get_embeddings(),
        collection_name=collection_name,
    )
    documents = vectorstore.get().get("documents") or []
    return len(documents)


def ingest_pdf(file_path: str, collection_name: str = DEFAULT_COLLECTION):
    loader = PyPDFLoader(file_path)
    docs = loader.load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)
    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        collection_name=collection_name,
        persist_directory=DEFAULT_PERSIST_DIR
    )
    return vectorstore


def ensure_pdf_ingested(
    file_path: str = DEFAULT_PDF,
    persist_dir: str = DEFAULT_PERSIST_DIR,
    collection_name: str = DEFAULT_COLLECTION,
) -> bool:
    """Ingest the PDF when Chroma is missing or empty. Returns True if ingest ran."""
    if os.path.isdir(persist_dir) and chroma_document_count(persist_dir, collection_name) > 0:
        return False

    ingest_pdf(file_path, collection_name=collection_name)
    return True


if __name__ == "__main__":
    ingest_pdf(DEFAULT_PDF)
    print("Ingestion complete. chroma_db should now exist.")
