from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from ingest import ensure_pdf_ingested
from rag import get_rag_chain

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

rag_query = None


@app.on_event("startup")
def on_startup():
    global rag_query
    ingested = ensure_pdf_ingested()
    if ingested:
        print("Chroma was empty or missing; ingested data/dummy.pdf")
    else:
        print("Chroma already has documents; skipping ingest")
    rag_query = get_rag_chain()


class Question(BaseModel):
    question: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask")
def ask(q: Question):
    result = rag_query(q.question)
    return result
