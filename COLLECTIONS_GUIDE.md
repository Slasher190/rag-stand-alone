# Collections Guide - Managing Independent Document Collections

This guide explains how to use the Collections feature in RAG-Anything to manage separate document collections (e.g., physics, math, etc.) with independent knowledge bases.

## Overview

The Collections feature allows you to:
- **Create separate collections** for different topics (physics, math, etc.)
- **Upload documents** to specific collections
- **Query individual collections** or **combine multiple collections**
- **Isolate knowledge bases** so each collection has its own graph and vector storage

## Quick Start

### 1. Start the Server with Collection Support

```bash
python run_web_ui_with_collections.py
```

This starts the server with collection support enabled. The server will be available at `http://localhost:9621`.

### 2. List Available Collections

```bash
curl http://localhost:9621/collections/list
```

Response:
```json
{
  "collections": ["default"],
  "total": 1
}
```

### 3. Create a New Collection

Collections are created automatically when you first upload a document or insert text. For example, to create a "physics" collection:

```bash
curl -X POST http://localhost:9621/collections/physics/upload \
  -F "file=@physics_textbook.pdf"
```

### 4. Upload Documents to Collections

**Upload to Physics Collection:**
```bash
curl -X POST http://localhost:9621/collections/physics/upload \
  -F "file=@quantum_mechanics.pdf"
```

**Upload to Math Collection:**
```bash
curl -X POST http://localhost:9621/collections/math/upload \
  -F "file=@calculus_textbook.pdf"
```

### 5. Insert Text to Collections

**Insert text to Physics Collection:**
```bash
curl -X POST http://localhost:9621/collections/physics/text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Quantum mechanics is a fundamental theory in physics...",
    "doc_id": "physics_intro_1"
  }'
```

### 6. Query Collections

#### Query a Single Collection

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is quantum mechanics?",
    "collection": "physics",
    "mode": "hybrid"
  }'
```

#### Query Multiple Collections (Combined)

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What are the mathematical foundations of quantum mechanics?",
    "collections": ["physics", "math"],
    "mode": "hybrid",
    "merge_strategy": "combine"
  }'
```

#### Query Multiple Collections (Synthesized)

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How do physics and math relate?",
    "collections": ["physics", "math"],
    "mode": "hybrid",
    "merge_strategy": "synthesize"
  }'
```

### 7. Get Collection Information

```bash
curl http://localhost:9621/collections/physics/info
```

Response:
```json
{
  "name": "physics",
  "workspace": "physics",
  "working_dir": "./rag_storage/physics",
  "doc_count": 5,
  "initialized": true
}
```

### 8. Delete a Collection

```bash
curl -X DELETE http://localhost:9621/collections/physics
```

## API Reference

### Endpoints

#### `GET /collections/list`
List all available collections.

**Response:**
```json
{
  "collections": ["default", "physics", "math"],
  "total": 3
}
```

#### `GET /collections/{collection_name}/info`
Get information about a specific collection.

**Response:**
```json
{
  "name": "physics",
  "workspace": "physics",
  "working_dir": "./rag_storage/physics",
  "doc_count": 5,
  "initialized": true
}
```

#### `POST /collections/query`
Query with collection support.

**Request Body:**
```json
{
  "query": "Your question here",
  "collection": "physics",           // Single collection (optional)
  "collections": ["physics", "math"], // Multiple collections (optional)
  "mode": "hybrid",                   // Query mode: local, global, hybrid, naive, mix, bypass
  "merge_strategy": "combine",        // "combine" or "synthesize" (for multiple collections)
  "top_k": 60,                        // Number of top items to retrieve (optional)
  "include_references": true          // Include references in response (optional)
}
```

**Response:**
```json
{
  "response": "Answer text...",
  "collection": "physics",             // Single collection queried
  "collections": ["physics", "math"],  // Multiple collections queried
  "references": [...]                  // Reference list (if include_references=true)
}
```

#### `POST /collections/{collection_name}/upload`
Upload a document to a specific collection.

**Request:** Multipart form data with `file` field.

**Response:**
```json
{
  "status": "success",
  "message": "File uploaded to physics collection. Processing started.",
  "collection": "physics",
  "file_path": "./rag_storage/physics/inputs/quantum_mechanics.pdf"
}
```

#### `POST /collections/{collection_name}/text`
Insert text into a specific collection.

**Request Body:**
```json
{
  "text": "Text content to insert...",
  "doc_id": "optional_document_id"
}
```

**Response:**
```json
{
  "status": "success",
  "collection": "physics",
  "doc_id": "optional_document_id"
}
```

#### `DELETE /collections/{collection_name}`
Delete a collection and its data.

**Response:**
```json
{
  "status": "success",
  "message": "Collection 'physics' deleted"
}
```

## Python Examples

### Using the Collection Manager Directly

```python
from raganything.collection_manager import CollectionManager
from lightrag.llm.ollama import ollama_model_complete, ollama_embed
from lightrag.utils import EmbeddingFunc

# Initialize collection manager
collection_manager = CollectionManager(base_working_dir="./rag_storage")

# Set up model functions
async def llm_model_func(prompt, system_prompt=None, **kwargs):
    return await ollama_model_complete(
        prompt=prompt,
        system_prompt=system_prompt,
        host="http://localhost:11434",
        model="deepseek-v3.1:671b-cloud",
        **kwargs
    )

embedding_func = EmbeddingFunc(
    embedding_dim=1024,
    max_token_size=8192,
    func=lambda texts: ollama_embed(
        texts=texts,
        embed_model="bge-m3:latest",
        host="http://localhost:11434"
    )
)

collection_manager.set_model_functions(
    llm_model_func=llm_model_func,
    embedding_func=embedding_func
)

# Create collections
await collection_manager.get_or_create_collection("physics")
await collection_manager.get_or_create_collection("math")

# Upload documents
await collection_manager.upload_to_collection(
    "physics",
    "quantum_mechanics.pdf"
)

# Query single collection
result = await collection_manager.query_collection(
    "physics",
    "What is quantum mechanics?",
    mode="hybrid"
)

# Query multiple collections
result = await collection_manager.query_multiple_collections(
    ["physics", "math"],
    "What are the mathematical foundations of quantum mechanics?",
    mode="hybrid",
    merge_strategy="synthesize"
)
```

## How It Works

### Data Isolation

Each collection uses:
- **Separate workspace**: LightRAG's `workspace` parameter ensures data isolation in shared storage (Qdrant, Redis, MongoDB, Neo4j)
- **Separate working directory**: Files are stored in `{base_working_dir}/{collection_name}/`
- **Independent knowledge graph**: Each collection has its own entities, relations, and chunks

### Storage Structure

```
rag_storage/
├── default/
│   ├── inputs/
│   ├── output/
│   └── ...
├── physics/
│   ├── inputs/
│   ├── output/
│   └── ...
└── math/
    ├── inputs/
    ├── output/
    └── ...
```

### Query Modes

- **Single Collection**: Query one collection's knowledge base
- **Multiple Collections (Combine)**: Get results from all collections and combine them
- **Multiple Collections (Synthesize)**: Use LLM to synthesize a unified answer from multiple collection results

## Best Practices

1. **Use descriptive collection names**: Use clear, lowercase names (e.g., "physics", "math", "biology")
2. **Organize by topic**: Group related documents in the same collection
3. **Use synthesize for cross-collection queries**: When querying multiple collections, use "synthesize" merge strategy for better answers
4. **Monitor collection sizes**: Large collections may take longer to query
5. **Clean up unused collections**: Delete collections you no longer need to save storage

## Troubleshooting

### Collection Not Found
- Ensure the collection exists by checking `/collections/list`
- Collections are created automatically on first upload/insert

### Query Returns Empty Results
- Check if documents have been processed successfully
- Verify the collection has documents: `GET /collections/{name}/info`
- Try different query modes (local, global, hybrid)

### Multiple Collection Queries Are Slow
- Use "combine" instead of "synthesize" for faster results
- Reduce the number of collections queried simultaneously
- Check if collections are too large

## Next Steps

- See `API_EXAMPLES.md` for more API examples
- Check `README.md` for general RAG-Anything usage
- Explore the code in `raganything/collection_manager.py` for advanced usage

