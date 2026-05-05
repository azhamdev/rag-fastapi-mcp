from sentence_transformers import SentenceTransformer
from chonkie import SemanticChunker

print("Initializing chunker...")

embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

chunker = SemanticChunker(
    embedding_model="all-MiniLM-L6-v2",
    threshold=0.5,
    chunk_size=150,
)

def process_text_into_chunks(text):
    """
    Process the input text into semantic chunks using the chunker.
    """

    chunks = chunker.chunk(text)
    return chunks