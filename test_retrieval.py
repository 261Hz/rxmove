import chromadb
from chromadb.utils import embedding_functions

client = chromadb.PersistentClient(path="./chroma_db")

ef = embedding_functions.SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2"
)

collection = client.get_collection(
    name="guidelines",
    embedding_function=ef
)

# test queries
queries = [
    "exercise recommendations for type 2 diabetes",
    "cardiovascular disease physical activity",
    "BMI and obesity weight loss",
]

for query in queries:
    print(f"\nQUERY: {query}")
    print("-" * 50)
    results = collection.query(
        query_texts=[query],
        n_results=2
    )
    for doc, meta in zip(results['documents'][0], results['metadatas'][0]):
        print(f"SOURCE: {meta['source']}")
        print(f"CHUNK: {doc[:200]}")
        print()