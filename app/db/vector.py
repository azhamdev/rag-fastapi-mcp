import chromadb
from chromadb.config import Settings

CHROMA_DATA_PATH = "./chroma_data"

chroma_client = chromadb.PersistentClient(path=CHROMA_DATA_PATH)

collection = chroma_client.get_or_create_collection(
    name="rag_documents",
    metadata={"hnsw:space": "cosine"},
)

def get_vector_collection():
    return collection