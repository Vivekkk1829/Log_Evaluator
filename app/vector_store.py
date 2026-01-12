# app/vector_store.py
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from app.config import settings

# 1. Setup the Embedder (The "Translator" from Text -> Numbers)
# We define it here because the Vector Store needs it to function.
embedder = GoogleGenerativeAIEmbeddings(
    model="models/embedding-001",
    google_api_key=settings.GEMINI_API_KEY
)

# 2. Setup the Connection
# This creates the client once. We import this 'vector_store' variable elsewhere.
vector_store = PineconeVectorStore(
    index_name=settings.PINECONE_INDEX_NAME,
    embedding=embedder,
    pinecone_api_key=settings.PINECONE_API_KEY
)

# 3. Helper Functions (Keep your logic clean)

async def search_similar_incidents(query_text: str, top_k: int = 3):
    """
    Searches Pinecone for similar past failures.
    Returns: List of Documents with metadata.
    """
    try:
        # asimilarity_search returns a list of Document objects
        return await vector_store.asimilarity_search(query_text, k=top_k)
    except Exception as e:
        print(f"⚠️ Pinecone Search Failed: {e}")
        return []

async def store_incident_fingerprint(incident, fingerprint_text: str):
    """
    Stores the INCIDENT problem signature in Pinecone.
    """
    try:
        metadata = {
            "incident_id": incident.id,
            "signature": incident.signature,
            "service": incident.service,
            "project": incident.project,
            "severity": incident.severity
        }
        # We add the text (fingerprint) + metadata
        await vector_store.aadd_texts(texts=[fingerprint_text], metadatas=[metadata])
        print(f"🌲 Indexed incident #{incident.id} in Pinecone.")
    except Exception as e:
        print(f"❌ Pinecone Indexing Failed: {e}")