#!/usr/bin/env python
"""
Standalone RAG-Anything Server
Independent of LightRAG API constraints
"""

import os
import sys
from pathlib import Path

# Set up environment variables
# Note: These can be overridden by .env file or system environment variables
# Only set defaults here if not already set in environment
default_env_vars = {
    # Core LLM & Embedding Configuration
    'LLM_BINDING': 'ollama',
    'LLM_BINDING_HOST': 'http://localhost:11434',
    'LLM_MODEL': 'deepseek-v3.1:671b-cloud',
    'LLM_BINDING_API_KEY': '',  # Optional API key
    'EMBEDDING_BINDING': 'ollama',
    'EMBEDDING_BINDING_HOST': 'http://localhost:11434',
    'EMBEDDING_MODEL': 'bge-m3:latest',
    'EMBEDDING_BINDING_API_KEY': '',  # Optional API key
    'EMBEDDING_DIM': '1024',
    
    # Storage Configuration
    'QDRANT_URL': 'http://localhost:6333',
    'QDRANT_API_KEY': '',  # Optional API key
    'LIGHTRAG_VECTOR_STORAGE': 'QdrantVectorDBStorage',
    'LIGHTRAG_KV_STORAGE': 'RedisKVStorage',  # Optional: RedisKVStorage, PGKVStorage
    'LIGHTRAG_DOC_STATUS_STORAGE': 'MongoDocStatusStorage',  # Optional: MongoDocStatusStorage, RedisDocStatusStorage
    'LIGHTRAG_GRAPH_STORAGE': 'Neo4JStorage',  # Optional: Neo4JStorage, PGGraphStorage
    'REDIS_URI': 'redis://localhost:6379',
    'MONGO_URI': 'mongodb://localhost:27017/',
    'MONGO_DATABASE': 'raganything_test',
    'NEO4J_URI': 'bolt://localhost:7687',
    'NEO4J_USERNAME': 'neo4j',
    'NEO4J_PASSWORD': 'password',
    'NEO4J_DATABASE': 'neo4j',
    
    # Server Configuration
    'HOST': '0.0.0.0',
    'PORT': '9621',
    'TIMEOUT': '7200',
    'DEFAULT_LLM_TIMEOUT': '7200',
    'DEFAULT_EMBEDDING_TIMEOUT': '600',
    
    # Performance Configuration
    'ENABLE_LLM_CACHE': 'true',
    'ENABLE_LLM_CACHE_FOR_EXTRACT': 'true',
    'CHUNK_SIZE': '1200',
    'CHUNK_OVERLAP_SIZE': '100',
    'EMBEDDING_BATCH_NUM': '8',
    'EMBEDDING_FUNC_MAX_ASYNC': '2',
    'MAX_ASYNC': '2',
    'MAX_PARALLEL_INSERT': '4',
    
    # RAGAnything Configuration (Optional - have defaults)
    'WORKING_DIR': './rag_storage',
    'PARSE_METHOD': 'auto',
    'OUTPUT_DIR': './output',
    'PARSER': 'mineru',
    'DISPLAY_CONTENT_STATS': 'true',
    'ENABLE_IMAGE_PROCESSING': 'true',
    'ENABLE_TABLE_PROCESSING': 'true',
    'ENABLE_EQUATION_PROCESSING': 'true',
    'MAX_CONCURRENT_FILES': '1',
    'SUPPORTED_FILE_EXTENSIONS': '.pdf,.jpg,.jpeg,.png,.bmp,.tiff,.tif,.gif,.webp,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.md',
    'RECURSIVE_FOLDER_PROCESSING': 'true',
    'CONTEXT_WINDOW': '1',
    'CONTEXT_MODE': 'page',
    'MAX_CONTEXT_TOKENS': '2000',
    'INCLUDE_HEADERS': 'true',
    'INCLUDE_CAPTIONS': 'true',
    'CONTEXT_FILTER_CONTENT_TYPES': 'text',
    'CONTENT_FORMAT': 'minerU',
    
    # LightRAG Query Configuration (Optional - have defaults)
    'TOP_K': '60',
    'HISTORY_TURNS': '3',
    'COSINE_THRESHOLD': '0.2',
    'MAX_TOKEN_TEXT_CHUNK': '4000',
    'MAX_TOKEN_RELATION_DESC': '4000',
    'MAX_TOKEN_ENTITY_DESC': '4000',
    'MAX_GRAPH_NODES': '1000',
    
    # LightRAG Summary Configuration (Optional - have defaults)
    'SUMMARY_LANGUAGE': 'English',
    'FORCE_LLM_SUMMARY_ON_MERGE': '6',
    'MAX_TOKEN_SUMMARY': '500',
    
    # LightRAG LLM Configuration (Optional - have defaults)
    'TEMPERATURE': '0',
    'MAX_TOKENS': '32768',
    
    # LightRAG Logging Configuration (Optional - have defaults)
    'LOG_LEVEL': 'INFO',
    'VERBOSE': 'false',
    'LOG_MAX_BYTES': '10485760',
    'LOG_BACKUP_COUNT': '5',
}

# Only set environment variables that aren't already set
# This allows .env file or system env vars to override defaults
for key, value in default_env_vars.items():
    if key not in os.environ:
        os.environ[key] = value

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Patch httpx timeout (same as original)
def patch_ollama_timeout():
    """Patch Ollama client to use configured timeout"""
    try:
        import httpx
        
        timeout_seconds = int(os.environ.get('TIMEOUT', '6000'))
        
        original_async_client_init = httpx.AsyncClient.__init__
        original_client_init = httpx.Client.__init__
        
        def patched_async_client_init(self, *args, timeout=None, **kwargs):
            if timeout is None:
                timeout = httpx.Timeout(
                    connect=60.0,
                    read=timeout_seconds,
                    write=60.0,
                    pool=60.0
                )
            elif isinstance(timeout, (int, float)):
                timeout = httpx.Timeout(timeout)
            return original_async_client_init(self, *args, timeout=timeout, **kwargs)
        
        def patched_client_init(self, *args, timeout=None, **kwargs):
            if timeout is None:
                timeout = httpx.Timeout(
                    connect=60.0,
                    read=timeout_seconds,
                    write=60.0,
                    pool=60.0
                )
            elif isinstance(timeout, (int, float)):
                timeout = httpx.Timeout(timeout)
            return original_client_init(self, *args, timeout=timeout, **kwargs)
        
        httpx.AsyncClient.__init__ = patched_async_client_init
        httpx.Client.__init__ = patched_client_init
        
        print(f'[OK] Patched Ollama client timeout: {timeout_seconds}s for read operations')
        
    except Exception as e:
        print(f'[WARNING] Could not patch Ollama timeout: {e}')

# Apply patches BEFORE importing
patch_ollama_timeout()

if __name__ == "__main__":
    import uvicorn
    
    print('[INFO] Starting RAG-Anything Standalone API Server...')
    print('[INFO] Server will be available at: http://localhost:9621')
    print('[INFO] API Documentation: http://localhost:9621/docs')
    print('[INFO] Press Ctrl+C to stop the server')
    
    uvicorn.run(
        "api_server.main:app",
        host=os.environ.get('HOST', '0.0.0.0'),
        port=int(os.environ.get('PORT', '9621')),
        reload=False,
        log_level="info"
    )

