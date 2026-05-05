from fastapi import FastAPI, UploadFile, File, Depends, BackgroundTasks, HTTPException, Query
from sqlmodel import Session, select
from typing import List
import shutil
import os
import uuid
import fitz

from app.db.metadata import engine, create_db_and_tables, get_session, Document
from app.db.vector import collection
from app.core.chunker import process_text_into_chunks, embedding_model

app = FastAPI(title="RAG Engine API & MCP")

@app.on_event("startup")
def on_startup():
    create_db_and_tables()
    if not os.path.exists("uploads"):
        os.makedirs("uploads")

def extract_text(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == ".pdf":
        text = ""
        with fitz.open(file_path) as doc:
            for page in doc:
                text += page.get_text()
        return text
    else:
        # Asumsi file teks, coba UTF-8 lalu Latin-1
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            with open(file_path, "r", encoding="latin-1") as f:
                return f.read()

def process_document_task(doc_id: int, file_path:str):
    """
    Background task to process the uploaded document: Read file -> Chonkie Chunking -> ChromaDB
    """

    with Session(engine) as session:
        db_doc = session.get(Document, doc_id)
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                text = extract_text(file_path)

                if not text.strip():
                    raise ValueError("Dokumen kosong atau tidak bisa dibaca.")

                chunks = process_text_into_chunks(text)
                texts = [c.text for c in chunks]
                embeddings = embedding_model.encode(texts).tolist()

                ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
                metadatas= [{"doc_id": doc_id, "source": db_doc.filename} for _ in texts]  # ty:ignore[unresolved-attribute]

                collection.add(
                    ids=ids,
                    embeddings=embeddings,
                    documents=texts,
                    metadatas=metadatas  # ty:ignore[invalid-argument-type]
                )

                if db_doc:
                    db_doc.status = "completed"
                    session.add(db_doc)
                    session.commit()
        except Exception as e:
            if db_doc:
                db_doc.status = f"failed: {str(e)}"
                session.add(db_doc)
                session.commit()


# --- ENDPOINTS ---

@app.post("/upload/")
async def upload_document(
    background_tasks: BackgroundTasks, 
    file: UploadFile = File(...), 
    session: Session = Depends(get_session)
):
    # 1. Simpan metadata awal ke SQLite
    db_doc = Document(filename=file.filename, status="processing")  # ty:ignore[invalid-argument-type]
    session.add(db_doc)
    session.commit()
    session.refresh(db_doc)

    # 2. Simpan file fisik
    file_path = f"uploads/{db_doc.id}_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 3. Jalankan pemrosesan di background
    background_tasks.add_task(process_document_task, db_doc.id, file_path)  # ty:ignore[invalid-argument-type]

    return {"message": "File uploaded and processing started", "document_id": db_doc.id}

@app.get("/documents/", response_model=List[Document])
def get_all_documents(session: Session = Depends(get_session)):
    return session.exec(select(Document)).all()

@app.get("/documents/{doc_id}", response_model=Document)
def get_document_by_id(doc_id: int, session: Session = Depends(get_session)):
    db_doc = session.get(Document, doc_id)
    if not db_doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return db_doc

@app.get("/search/")
def search_documents(q: str = Query(...)):
    # 1. Embed query user
    query_embedding = embedding_model.encode([q]).tolist()

    # 2. Search di ChromaDB
    results = collection.query(
        query_embeddings=query_embedding,
        n_results=3  # Ambil 3 chunk paling relevan
    )

    return {
        "query": q,
        "results": results["documents"][0],  # ty:ignore[not-subscriptable]
        "metadata": results["metadatas"][0]  # ty:ignore[not-subscriptable]
    }