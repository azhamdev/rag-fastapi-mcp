import httpx

# Sesuaikan jika port FastAPI berbeda
BASE_URL = "http://127.0.0.1:8000"

async def fetch_all_docs():
    """Mengambil metadata semua dokumen dari SQLite via FastAPI."""
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{BASE_URL}/documents/")
        response.raise_for_status()
        return response.json()

async def query_rag_engine(query: str):
    """Mengirim query ke RAG engine dan mengembalikan konteks teks."""
    async with httpx.AsyncClient() as client:
        params = {"q": query}
        response = await client.get(f"{BASE_URL}/search/", params=params)
        response.raise_for_status()
        
        data = response.json()
        # Menggabungkan hasil chunks yang ditemukan oleh ChromaDB
        combined_text = "\n\n---\n\n".join(data["results"])
        return combined_text