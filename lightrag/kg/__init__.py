"""
LightRAG Knowledge Graph Storage - Local copy
"""
from typing import Dict, Type
from lightrag.base import (
    BaseKVStorage,
    BaseVectorStorage,
    BaseGraphStorage,
    DocStatusStorage,
)

# Import all storage implementations
from .json_kv_impl import JsonKVStorage
from .json_doc_status_impl import JsonDocStatusStorage
from .nano_vector_db_impl import NanoVectorDBStorage
from .networkx_impl import NetworkXStorage

# Optional storage implementations (may require additional dependencies)
try:
    from .faiss_impl import FaissVectorDBStorage
except ImportError:
    FaissVectorDBStorage = None

try:
    from .milvus_impl import MilvusVectorDBStorage
except ImportError:
    MilvusVectorDBStorage = None

try:
    from .neo4j_impl import Neo4JStorage
except ImportError:
    Neo4JStorage = None

try:
    from .memgraph_impl import MemgraphStorage
except ImportError:
    MemgraphStorage = None

try:
    from .mongo_impl import (
        MongoKVStorage,
        MongoDocStatusStorage,
        MongoGraphStorage,
        MongoVectorDBStorage,
    )
except ImportError:
    MongoKVStorage = None
    MongoDocStatusStorage = None
    MongoGraphStorage = None
    MongoVectorDBStorage = None

try:
    from .postgres_impl import (
        PGKVStorage,
        PGVectorStorage,
        PGDocStatusStorage,
        PGGraphStorage,
    )
except ImportError:
    PGKVStorage = None
    PGVectorStorage = None
    PGDocStatusStorage = None
    PGGraphStorage = None

try:
    from .qdrant_impl import QdrantVectorDBStorage
except ImportError:
    QdrantVectorDBStorage = None

try:
    from .redis_impl import RedisKVStorage, RedisDocStatusStorage
except ImportError:
    RedisKVStorage = None
    RedisDocStatusStorage = None

# STORAGES dictionary mapping storage names to their classes
STORAGES: Dict[str, Type] = {
    # KV Storage
    "JsonKVStorage": JsonKVStorage,
    "MongoKVStorage": MongoKVStorage,
    "PGKVStorage": PGKVStorage,
    "RedisKVStorage": RedisKVStorage,
    # Vector Storage
    "NanoVectorDBStorage": NanoVectorDBStorage,
    "FaissVectorDBStorage": FaissVectorDBStorage,
    "MilvusVectorDBStorage": MilvusVectorDBStorage,
    "MongoVectorDBStorage": MongoVectorDBStorage,
    "PGVectorStorage": PGVectorStorage,
    "QdrantVectorDBStorage": QdrantVectorDBStorage,
    # Graph Storage
    "NetworkXStorage": NetworkXStorage,
    "Neo4JStorage": Neo4JStorage,
    "MemgraphStorage": MemgraphStorage,
    "MongoGraphStorage": MongoGraphStorage,
    "PGGraphStorage": PGGraphStorage,
    # Doc Status Storage
    "JsonDocStatusStorage": JsonDocStatusStorage,
    "MongoDocStatusStorage": MongoDocStatusStorage,
    "PGDocStatusStorage": PGDocStatusStorage,
    "RedisDocStatusStorage": RedisDocStatusStorage,
}


def verify_storage_implementation(storage_type: str, storage_name: str) -> None:
    """
    Verify that a storage implementation exists and is compatible with the storage type.
    
    Args:
        storage_type: The type of storage (e.g., "KV_STORAGE", "VECTOR_STORAGE")
        storage_name: The name of the storage implementation (e.g., "JsonKVStorage")
    
    Raises:
        ValueError: If the storage implementation is not found or is None
    """
    if storage_name not in STORAGES:
        raise ValueError(
            f"Storage implementation '{storage_name}' not found. "
            f"Available storage implementations: {list(STORAGES.keys())}"
        )
    
    storage_class = STORAGES[storage_name]
    if storage_class is None:
        raise ValueError(
            f"Storage implementation '{storage_name}' is not available. "
            f"It may require additional dependencies that are not installed."
        )
    
    # Verify that the storage class is compatible with the storage type
    try:
        if storage_type == "KV_STORAGE":
            if not issubclass(storage_class, BaseKVStorage):
                raise ValueError(
                    f"Storage '{storage_name}' is not a valid KV storage implementation. "
                    f"It must be a subclass of BaseKVStorage."
                )
        elif storage_type == "VECTOR_STORAGE":
            if not issubclass(storage_class, BaseVectorStorage):
                raise ValueError(
                    f"Storage '{storage_name}' is not a valid Vector storage implementation. "
                    f"It must be a subclass of BaseVectorStorage."
                )
        elif storage_type == "GRAPH_STORAGE":
            if not issubclass(storage_class, BaseGraphStorage):
                raise ValueError(
                    f"Storage '{storage_name}' is not a valid Graph storage implementation. "
                    f"It must be a subclass of BaseGraphStorage."
                )
        elif storage_type == "DOC_STATUS_STORAGE":
            if not issubclass(storage_class, DocStatusStorage):
                raise ValueError(
                    f"Storage '{storage_name}' is not a valid Doc Status storage implementation. "
                    f"It must be a subclass of DocStatusStorage."
                )
        else:
            raise ValueError(f"Unknown storage type: {storage_type}")
    except TypeError:
        # Handle case where storage_class might not be a class
        raise ValueError(
            f"Storage '{storage_name}' is not a valid class. "
            f"It may require additional dependencies that are not installed."
        )


# STORAGE_ENV_REQUIREMENTS maps storage implementation names to required environment variables
STORAGE_ENV_REQUIREMENTS: Dict[str, list[str]] = {
    # KV Storage
    "JsonKVStorage": [],  # No environment variables required (local file-based)
    "MongoKVStorage": ["MONGO_URI"],
    "PGKVStorage": ["POSTGRES_HOST"],
    "RedisKVStorage": ["REDIS_URI"],
    # Vector Storage
    "NanoVectorDBStorage": [],  # No environment variables required (local file-based)
    "FaissVectorDBStorage": [],  # No environment variables required (local file-based)
    "MilvusVectorDBStorage": ["MILVUS_URI"],
    "MongoVectorDBStorage": ["MONGO_URI"],
    "PGVectorStorage": ["POSTGRES_HOST"],
    "QdrantVectorDBStorage": ["QDRANT_URL"],
    # Graph Storage
    "NetworkXStorage": [],  # No environment variables required (local file-based)
    "Neo4JStorage": ["NEO4J_URI", "NEO4J_USERNAME", "NEO4J_PASSWORD"],
    "MemgraphStorage": ["MEMGRAPH_URI"],  # Typically uses Neo4j-compatible URI
    "MongoGraphStorage": ["MONGO_URI"],
    "PGGraphStorage": ["POSTGRES_HOST"],
    # Doc Status Storage
    "JsonDocStatusStorage": [],  # No environment variables required (local file-based)
    "MongoDocStatusStorage": ["MONGO_URI"],
    "PGDocStatusStorage": ["POSTGRES_HOST"],
    "RedisDocStatusStorage": ["REDIS_URI"],
}


__all__ = ["STORAGES", "verify_storage_implementation", "STORAGE_ENV_REQUIREMENTS"]
