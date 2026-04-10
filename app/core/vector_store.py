import chromadb
from openai import OpenAI
from app.core.config import settings

chroma_client = chromadb.PersistentClient(path=settings.chroma_db_path)
collection = chroma_client.get_or_create_collection(settings.chroma_collection_name)
openai_client= OpenAI(api_key=settings.openai_api_key)


def embed(text: str) -> list[float]:
    response = openai_client.embeddings.create(
        input=text,
        model=settings.openai_embedding_model
    )
    return response.data[0].embedding
    