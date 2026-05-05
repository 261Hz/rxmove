import os
import chromadb
from chromadb.utils import embedding_functions

# initialize chromadb
client = chromadb.PersistentClient(path="./chroma_db")

# use sentence transformers for embeddings
ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

# delete collection if it exists and recreate
try:
    client.delete_collection("guidelines")
except:
    pass

collection = client.create_collection(
    name="guidelines",
    embedding_function=ef
)

def chunk_text(text, chunk_size=250, overlap=50):
    words = text.split()
    chunks = []
    for i in range(0, len(words), chunk_size - overlap):
        chunk = ' '.join(words[i:i + chunk_size])
        if len(chunk.strip()) > 50:
            chunks.append(chunk)
    return chunks

corpus_dir = "./corpus"
total_chunks = 0

for filename in os.listdir(corpus_dir):
    if filename.endswith('.txt'):
        with open(f"{corpus_dir}/{filename}", 'r', encoding='utf-8') as f:
            text = f.read()

        chunks = chunk_text(text)

        collection.add(
            documents=chunks,
            ids=[f"{filename}_{i}" for i in range(len(chunks))],
            metadatas=[{"source": filename} for _ in chunks]
        )

        print(f"added {len(chunks)} chunks from {filename}")
        total_chunks += len(chunks)

print(f"\ntotal chunks in database: {total_chunks}")