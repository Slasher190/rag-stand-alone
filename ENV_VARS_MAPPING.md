# Environment Variables Mapping

This document maps all environment variables used in the project to their actual usage locations.

## ✅ Currently Mapped in `run_server.py`

### Core LLM & Embedding Configuration
- `LLM_BINDING` ✅ - Used in LightRAG to select LLM provider
- `LLM_BINDING_HOST` ✅ - Used in LightRAG for LLM server URL
- `LLM_MODEL` ✅ - Used in LightRAG for model selection
- `EMBEDDING_BINDING` ✅ - Used in LightRAG to select embedding provider
- `EMBEDDING_BINDING_HOST` ✅ - Used in LightRAG for embedding server URL
- `EMBEDDING_MODEL` ✅ - Used in LightRAG for embedding model selection

### Storage Configuration
- `QDRANT_URL` ✅ - Used in LightRAG for vector storage
- `LIGHTRAG_VECTOR_STORAGE` ✅ - Used in LightRAG to select storage type
- `REDIS_URI` ✅ - Used in LightRAG for KV storage
- `MONGO_URI` ✅ - Used in LightRAG for document status storage
- `MONGO_DATABASE` ✅ - Used in LightRAG for MongoDB database name
- `NEO4J_URI` ✅ - Used in LightRAG for graph storage
- `NEO4J_USERNAME` ✅ - Used in LightRAG for Neo4j authentication
- `NEO4J_PASSWORD` ✅ - Used in LightRAG for Neo4j authentication
- `NEO4J_DATABASE` ✅ - Used in LightRAG for Neo4j database name

### Server Configuration
- `HOST` ✅ - Used in uvicorn for server host
- `PORT` ✅ - Used in uvicorn for server port
- `TIMEOUT` ✅ - Used in httpx timeout patch
- `DEFAULT_LLM_TIMEOUT` ✅ - Used in LightRAG for LLM timeout
- `DEFAULT_EMBEDDING_TIMEOUT` ✅ - Used in LightRAG for embedding timeout

### Performance Configuration
- `ENABLE_LLM_CACHE` ✅ - Used in LightRAG for LLM caching
- `ENABLE_LLM_CACHE_FOR_EXTRACT` ✅ - Used in LightRAG for extraction caching
- `CHUNK_SIZE` ✅ - Used in LightRAG for document chunking
- `CHUNK_OVERLAP_SIZE` ✅ - Used in LightRAG for chunk overlap
- `EMBEDDING_BATCH_NUM` ✅ - Used in LightRAG for embedding batch size
- `EMBEDDING_FUNC_MAX_ASYNC` ✅ - Used in LightRAG for embedding concurrency
- `MAX_ASYNC` ✅ - Used in LightRAG for max async operations
- `MAX_PARALLEL_INSERT` ✅ - Used in LightRAG for parallel inserts

## ⚠️ Missing from `run_server.py` (But Used in Code)

### RAGAnything Configuration (from `raganything/config.py`)
- `WORKING_DIR` ❌ - Default: `./rag_storage`
- `PARSE_METHOD` ❌ - Default: `auto`
- `OUTPUT_DIR` ❌ - Default: `./output`
- `PARSER` ❌ - Default: `mineru`
- `DISPLAY_CONTENT_STATS` ❌ - Default: `True`
- `ENABLE_IMAGE_PROCESSING` ❌ - Default: `True`
- `ENABLE_TABLE_PROCESSING` ❌ - Default: `True`
- `ENABLE_EQUATION_PROCESSING` ❌ - Default: `True`
- `MAX_CONCURRENT_FILES` ❌ - Default: `1`
- `SUPPORTED_FILE_EXTENSIONS` ❌ - Default: `.pdf,.jpg,...`
- `RECURSIVE_FOLDER_PROCESSING` ❌ - Default: `True`
- `CONTEXT_WINDOW` ❌ - Default: `1`
- `CONTEXT_MODE` ❌ - Default: `page`
- `MAX_CONTEXT_TOKENS` ❌ - Default: `2000`
- `INCLUDE_HEADERS` ❌ - Default: `True`
- `INCLUDE_CAPTIONS` ❌ - Default: `True`
- `CONTEXT_FILTER_CONTENT_TYPES` ❌ - Default: `text`
- `CONTENT_FORMAT` ❌ - Default: `minerU`

### LightRAG Query Configuration
- `TOP_K` ❌ - Default: `60` (from constants)
- `HISTORY_TURNS` ❌ - Default: `3`
- `COSINE_THRESHOLD` ❌ - Default: `0.2`
- `MAX_TOKEN_TEXT_CHUNK` ❌ - Default: `4000`
- `MAX_TOKEN_RELATION_DESC` ❌ - Default: `4000`
- `MAX_TOKEN_ENTITY_DESC` ❌ - Default: `4000`
- `MAX_GRAPH_NODES` ❌ - Default: `1000`

### LightRAG Summary Configuration
- `SUMMARY_LANGUAGE` ❌ - Default: `English`
- `FORCE_LLM_SUMMARY_ON_MERGE` ❌ - Default: `6`
- `MAX_TOKEN_SUMMARY` ❌ - Default: `500`

### LightRAG LLM Configuration
- `TEMPERATURE` ❌ - Default: `0`
- `MAX_TOKENS` ❌ - Default: `32768`
- `LLM_BINDING_API_KEY` ❌ - Optional API key
- `EMBEDDING_BINDING_API_KEY` ❌ - Optional API key
- `EMBEDDING_DIM` ❌ - Default: `1024`

### LightRAG Storage Configuration (Additional)
- `LIGHTRAG_KV_STORAGE` ❌ - Storage type selection
- `LIGHTRAG_DOC_STATUS_STORAGE` ❌ - Storage type selection
- `LIGHTRAG_GRAPH_STORAGE` ❌ - Storage type selection
- `POSTGRES_HOST` ❌ - PostgreSQL configuration
- `POSTGRES_PORT` ❌ - PostgreSQL configuration
- `POSTGRES_USER` ❌ - PostgreSQL configuration
- `POSTGRES_PASSWORD` ❌ - PostgreSQL configuration
- `POSTGRES_DATABASE` ❌ - PostgreSQL configuration
- `MILVUS_URI` ❌ - Milvus configuration
- `MILVUS_DB_NAME` ❌ - Milvus configuration

### LightRAG Ollama Options (from `binding_options.py`)
- `OLLAMA_LLM_NUM_CTX` ❌ - Context window size
- `OLLAMA_LLM_TEMPERATURE` ❌ - Temperature for LLM
- `OLLAMA_EMBEDDING_NUM_CTX` ❌ - Context window for embeddings
- `OLLAMA_EMBEDDING_TEMPERATURE` ❌ - Temperature for embeddings
- (Many more Ollama-specific options available)

### LightRAG OpenAI Options
- `OPENAI_LLM_TEMPERATURE` ❌ - Temperature for OpenAI
- `OPENAI_LLM_MAX_COMPLETION_TOKENS` ❌ - Max tokens
- `OPENAI_API_KEY` ❌ - OpenAI API key
- `OPENAI_API_BASE` ❌ - Custom OpenAI base URL

### LightRAG Azure Options
- `AZURE_OPENAI_API_KEY` ❌ - Azure API key
- `AZURE_OPENAI_ENDPOINT` ❌ - Azure endpoint
- `AZURE_OPENAI_API_VERSION` ❌ - Azure API version
- `AZURE_OPENAI_DEPLOYMENT` ❌ - Azure deployment name
- `AZURE_EMBEDDING_DEPLOYMENT` ❌ - Azure embedding deployment
- `AZURE_EMBEDDING_API_VERSION` ❌ - Azure embedding API version

### LightRAG Logging Configuration
- `LOG_LEVEL` ❌ - Default: `INFO`
- `VERBOSE` ❌ - Default: `False`
- `LOG_MAX_BYTES` ❌ - Default: `10485760`
- `LOG_BACKUP_COUNT` ❌ - Default: `5`
- `LOG_DIR` ❌ - Default: current directory

### LightRAG Server Configuration
- `WEBUI_TITLE` ❌ - Web UI title
- `WEBUI_DESCRIPTION` ❌ - Web UI description
- `OLLAMA_EMULATING_MODEL_TAG` ❌ - Model tag for emulation
- `WORKERS` ❌ - Number of workers
- `CORS_ORIGINS` ❌ - CORS allowed origins

### Storage Options (from `raganything/storage.py`)
- `AWS_ACCESS_KEY_ID` ❌ - AWS S3 configuration
- `AWS_SECRET_ACCESS_KEY` ❌ - AWS S3 configuration
- `AWS_REGION` ❌ - AWS S3 configuration
- `S3_BUCKET_NAME` ❌ - S3 bucket name
- `S3_ENDPOINT_URL` ❌ - S3 endpoint URL
- `MINIO_ENDPOINT` ❌ - MinIO configuration
- `MINIO_ACCESS_KEY` ❌ - MinIO configuration
- `MINIO_SECRET_KEY` ❌ - MinIO configuration
- `MINIO_BUCKET_NAME` ❌ - MinIO bucket name
- `MINIO_SECURE` ❌ - MinIO secure flag
- `ELASTICSEARCH_URL` ❌ - Elasticsearch configuration

## 📝 Notes

1. **Not all env vars need to be in `run_server.py`**: Many have sensible defaults and are only needed when customizing behavior.

2. **Optional vs Required**: 
   - ✅ Required: Core LLM, embedding, and storage configuration
   - ❌ Optional: Most RAGAnything and LightRAG advanced options have defaults

3. **Storage Selection**: The project uses environment variables to select storage backends, but defaults work if not specified.

4. **Binding Options**: Ollama and OpenAI have many optional parameters that can be set via env vars with `OLLAMA_LLM_*` and `OPENAI_LLM_*` prefixes.

## 🔧 Recommendation

The current `run_server.py` has all **essential** environment variables. The missing ones are:
- **Optional configuration** (have defaults)
- **Advanced features** (not needed for basic operation)
- **Alternative storage backends** (only needed if switching from default)

**Action**: Add commonly used optional variables with their defaults, or document that users can set them via `.env` file.

