# Environment Variables Usage Guide

## ✅ How Environment Variables Work

The system reads environment variables in **3 ways** (in priority order):

1. **System Environment Variables** (highest priority)
2. **`.env` file** (loaded by `python-dotenv`)
3. **Defaults in `run_server.py`** (lowest priority)

## 🎯 Key Point: You DON'T Need All Variables in `run_server.py`

**If you set environment variables (via `.env` file or system env), they will work automatically!**

### Example: Using MinIO Storage

Even though MinIO variables are NOT in `run_server.py`, you can still use MinIO by setting:

```bash
# In .env file or system environment
MINIO_ENDPOINT=http://localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=raganything-documents
MINIO_SECURE=true
```

The storage system will:
1. Read these from `os.getenv()` directly
2. Detect MinIO configuration
3. Automatically use MinIO for document storage

## 📋 Storage Selection Logic

### Document Storage (RAGAnything)
The system checks in this order:
1. **AWS S3** - If `AWS_ACCESS_KEY_ID` is set
2. **MinIO** - If `MINIO_ENDPOINT` is set (and S3 not set)
3. **Local** - If neither is set

### Database Storage (RAGAnything)
The system checks in this order:
1. **MongoDB** - If `MONGO_URI` is set (preferred)
2. **PostgreSQL** - If `POSTGRES_HOST` is set (and MongoDB not set)
3. **Error** - If neither is set (MongoDB is required for scalable storage)

### Vector Storage (LightRAG)
Selected via `LIGHTRAG_VECTOR_STORAGE`:
- `QdrantVectorDBStorage` - Uses `QDRANT_URL`
- `PGVectorStorage` - Uses PostgreSQL config
- `MilvusVectorStorage` - Uses `MILVUS_URI`

### Graph Storage (LightRAG)
Selected via `LIGHTRAG_GRAPH_STORAGE`:
- `Neo4JStorage` - Uses `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`
- `PGGraphStorage` - Uses PostgreSQL config

### KV Storage (LightRAG)
Selected via `LIGHTRAG_KV_STORAGE`:
- `RedisKVStorage` - Uses `REDIS_URI`
- `PGKVStorage` - Uses PostgreSQL config

## 🔧 How to Use Alternative Storage

### Example 1: Switch to MinIO
```bash
# Create .env file
cat > .env << EOF
# MinIO Configuration
MINIO_ENDPOINT=http://localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=raganything-documents
MINIO_SECURE=true

# Keep existing config
LLM_BINDING=ollama
LLM_BINDING_HOST=http://192.168.31.171:11434
# ... other vars
EOF
```

### Example 2: Switch to PostgreSQL for Graph Storage
```bash
# In .env file
LIGHTRAG_GRAPH_STORAGE=PGGraphStorage
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=postgres
POSTGRES_PASSWORD=password
POSTGRES_DATABASE=raganything
```

### Example 3: Switch to Milvus for Vector Storage
```bash
# In .env file
LIGHTRAG_VECTOR_STORAGE=MilvusVectorStorage
MILVUS_URI=http://localhost:19530
MILVUS_DB_NAME=lightrag
```

## ✅ Variables That Work Without Being in `run_server.py`

All these will work if you set them in `.env` or system environment:

### Storage Backends
- ✅ `MINIO_ENDPOINT`, `MINIO_ACCESS_KEY`, `MINIO_SECRET_KEY`, `MINIO_BUCKET_NAME`, `MINIO_SECURE`
- ✅ `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_REGION`, `S3_BUCKET_NAME`, `S3_ENDPOINT_URL`
- ✅ `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DATABASE`
- ✅ `MILVUS_URI`, `MILVUS_DB_NAME`, `MILVUS_USER`, `MILVUS_PASSWORD`
- ✅ `ELASTICSEARCH_URL`

### LightRAG Storage Selection
- ✅ `LIGHTRAG_KV_STORAGE` - Override KV storage type
- ✅ `LIGHTRAG_VECTOR_STORAGE` - Override vector storage type
- ✅ `LIGHTRAG_DOC_STATUS_STORAGE` - Override doc status storage type
- ✅ `LIGHTRAG_GRAPH_STORAGE` - Override graph storage type

### Advanced LLM Options
- ✅ `OLLAMA_LLM_NUM_CTX` - Context window size
- ✅ `OLLAMA_LLM_TEMPERATURE` - Temperature for LLM
- ✅ `OLLAMA_LLM_TOP_K` - Top-k sampling
- ✅ `OLLAMA_EMBEDDING_NUM_CTX` - Embedding context window
- ✅ All other `OLLAMA_LLM_*` and `OLLAMA_EMBEDDING_*` options

### OpenAI/Azure Options
- ✅ `OPENAI_API_KEY` - OpenAI API key
- ✅ `OPENAI_API_BASE` - Custom OpenAI base URL
- ✅ `AZURE_OPENAI_API_KEY` - Azure API key
- ✅ `AZURE_OPENAI_ENDPOINT` - Azure endpoint
- ✅ `AZURE_OPENAI_API_VERSION` - Azure API version
- ✅ `AZURE_OPENAI_DEPLOYMENT` - Azure deployment name

## 📝 Summary

**Yes, you're correct!** 

- ✅ Variables with ❌ in `ENV_VARS_MAPPING.md` will still work if you set them
- ✅ The system reads directly from `os.getenv()` 
- ✅ `run_server.py` only provides **defaults** for common variables
- ✅ You can override or add any variable via `.env` file or system environment
- ✅ Storage selection is **automatic** based on which env vars are set

**Example**: Set `MINIO_ENDPOINT` → System automatically uses MinIO for document storage! 🎉

