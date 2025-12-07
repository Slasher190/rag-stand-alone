"""
Collection Manager for managing multiple RAG collections

This module provides functionality to manage separate document collections
(e.g., physics, math, etc.) with independent knowledge bases that can be
queried separately or together.
"""

import os
import asyncio
from typing import Dict, Optional, List, Any, Callable
from pathlib import Path
from lightrag.utils import EmbeddingFunc, logger
from raganything import RAGAnything, RAGAnythingConfig


class CollectionManager:
    """
    Manages multiple RAG collections with independent knowledge bases.
    
    Each collection has its own:
    - Working directory
    - Workspace (for data isolation in shared storage)
    - RAGAnything instance
    - Knowledge graph
    
    Collections can be queried independently or together.
    """
    
    def __init__(self, base_working_dir: str = "./rag_storage"):
        """
        Initialize collection manager.
        
        Args:
            base_working_dir: Base directory for all collections
        """
        self.base_working_dir = Path(base_working_dir)
        self.collections: Dict[str, RAGAnything] = {}
        self.default_collection = "default"
        self._llm_model_func: Optional[Callable] = None
        self._embedding_func: Optional[EmbeddingFunc] = None
        self._vision_model_func: Optional[Callable] = None
        self._config_kwargs: Dict[str, Any] = {}
        self._lightrag_kwargs: Dict[str, Any] = {}
        
    def set_model_functions(
        self,
        llm_model_func: Callable,
        embedding_func: EmbeddingFunc,
        vision_model_func: Optional[Callable] = None
    ):
        """
        Set model functions to be used for all collections.
        
        Args:
            llm_model_func: LLM model function
            embedding_func: Embedding function
            vision_model_func: Optional vision model function
        """
        self._llm_model_func = llm_model_func
        self._embedding_func = embedding_func
        self._vision_model_func = vision_model_func
    
    def set_config_kwargs(self, **kwargs):
        """
        Set configuration kwargs for all collections.
        
        Args:
            **kwargs: Configuration parameters (parser, parse_method, etc.)
        """
        self._config_kwargs.update(kwargs)
    
    def set_lightrag_kwargs(self, **kwargs):
        """
        Set LightRAG kwargs for all collections.
        
        Args:
            **kwargs: LightRAG parameters (top_k, chunk_size, etc.)
        """
        self._lightrag_kwargs.update(kwargs)
    
    async def get_or_create_collection(
        self,
        collection_name: str,
        workspace: Optional[str] = None,
        working_dir: Optional[str] = None
    ) -> RAGAnything:
        """
        Get existing collection or create new one.
        
        Args:
            collection_name: Name of the collection (e.g., "physics", "math")
            workspace: Optional workspace name (defaults to collection_name)
            working_dir: Optional custom working directory
            
        Returns:
            RAGAnything instance for the collection
        """
        if collection_name in self.collections:
            return self.collections[collection_name]
        
        if not self._llm_model_func or not self._embedding_func:
            raise ValueError(
                "Model functions must be set using set_model_functions() before creating collections"
            )
        
        # Use collection name as workspace if not specified
        if workspace is None:
            workspace = collection_name
        
        # Use collection-specific working directory
        if working_dir is None:
            working_dir = str(self.base_working_dir / collection_name)
        else:
            working_dir = str(Path(working_dir))
        
        # Create collection-specific config
        config = RAGAnythingConfig(
            working_dir=working_dir,
            **self._config_kwargs
        )
        
        # Create RAGAnything instance with collection-specific workspace
        collection_lightrag_kwargs = {
            **self._lightrag_kwargs,
            "workspace": workspace
        }
        
        rag = RAGAnything(
            config=config,
            llm_model_func=self._llm_model_func,
            embedding_func=self._embedding_func,
            vision_model_func=self._vision_model_func,
            lightrag_kwargs=collection_lightrag_kwargs
        )
        
        # Initialize the collection
        await rag._ensure_lightrag_initialized()
        
        self.collections[collection_name] = rag
        logger.info(f"✅ Created collection: {collection_name} (workspace: {workspace})")
        
        return rag
    
    async def list_collections(self) -> List[str]:
        """
        List all available collections.
        
        Returns:
            List of collection names
        """
        return list(self.collections.keys())
    
    async def get_collection(self, collection_name: str) -> Optional[RAGAnything]:
        """
        Get an existing collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            RAGAnything instance or None if not found
        """
        return self.collections.get(collection_name)
    
    async def query_collection(
        self,
        collection_name: str,
        query: str,
        mode: str = "mix",
        **kwargs
    ) -> str:
        """
        Query a specific collection.
        
        Args:
            collection_name: Name of the collection to query
            query: Query text
            mode: Query mode (local, global, hybrid, naive, mix, bypass)
            **kwargs: Additional query parameters
            
        Returns:
            Query result string
            
        Raises:
            ValueError: If collection not found
        """
        if collection_name not in self.collections:
            raise ValueError(
                f"Collection '{collection_name}' not found. "
                f"Available collections: {list(self.collections.keys())}"
            )
        
        rag = self.collections[collection_name]
        return await rag.aquery(query, mode=mode, **kwargs)
    
    async def query_multiple_collections(
        self,
        collection_names: List[str],
        query: str,
        mode: str = "mix",
        merge_strategy: str = "combine",
        **kwargs
    ) -> str:
        """
        Query multiple collections and merge results.
        
        Args:
            collection_names: List of collection names to query
            query: Query text
            mode: Query mode
            merge_strategy: How to merge results ("combine" or "synthesize")
            **kwargs: Additional query parameters
            
        Returns:
            Merged query result
        """
        if not collection_names:
            raise ValueError("At least one collection must be specified")
        
        # Validate collections exist
        missing = [name for name in collection_names if name not in self.collections]
        if missing:
            raise ValueError(
                f"Collections not found: {missing}. "
                f"Available: {list(self.collections.keys())}"
            )
        
        # Query each collection
        results = []
        for name in collection_names:
            try:
                result = await self.collections[name].aquery(query, mode=mode, **kwargs)
                results.append({
                    "collection": name,
                    "result": result
                })
            except Exception as e:
                logger.error(f"Error querying collection '{name}': {e}")
                results.append({
                    "collection": name,
                    "result": f"Error: {str(e)}"
                })
        
        if len(results) == 1:
            return results[0]["result"]
        
        # Merge results based on strategy
        if merge_strategy == "combine":
            # Simple combination
            combined = "\n\n".join([
                f"## From {r['collection']} collection:\n{r['result']}"
                for r in results
            ])
            return combined
        elif merge_strategy == "synthesize":
            # Use LLM to synthesize final answer
            if not self._llm_model_func:
                # Fallback to combine if no LLM
                return await self.query_multiple_collections(
                    collection_names, query, mode, "combine", **kwargs
                )
            
            # Build synthesis prompt
            collection_results = "\n\n".join([
                f"### {r['collection']} collection:\n{r['result']}"
                for r in results
            ])
            
            synthesis_prompt = f"""You have received answers to the following query from multiple knowledge collections:

Query: {query}

Answers from different collections:
{collection_results}

Please synthesize a comprehensive answer that combines the information from all collections, highlighting:
1. Common themes across collections
2. Unique insights from each collection
3. A unified, coherent response

Synthesized Answer:"""
            
            # Use LLM to synthesize
            synthesized = await self._llm_model_func(
                synthesis_prompt,
                system_prompt="You are an expert at synthesizing information from multiple sources into coherent, comprehensive answers."
            )
            
            return synthesized
        else:
            raise ValueError(f"Unknown merge_strategy: {merge_strategy}")
    
    async def upload_to_collection(
        self,
        collection_name: str,
        file_path: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Upload and process a document in a specific collection.
        
        Args:
            collection_name: Name of the collection
            file_path: Path to the file to upload
            **kwargs: Additional processing parameters
            
        Returns:
            Processing result dictionary
        """
        rag = await self.get_or_create_collection(collection_name)
        
        # Process document
        output_dir = kwargs.pop("output_dir", None) or str(
            self.base_working_dir / collection_name / "output"
        )
        
        await rag.process_document_complete(
            file_path=file_path,
            output_dir=output_dir,
            **kwargs
        )
        
        return {
            "status": "success",
            "collection": collection_name,
            "file_path": file_path
        }
    
    async def insert_text_to_collection(
        self,
        collection_name: str,
        text: str,
        doc_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Insert text into a specific collection.
        
        Args:
            collection_name: Name of the collection
            text: Text to insert
            doc_id: Optional document ID
            **kwargs: Additional parameters
            
        Returns:
            Insertion result dictionary
        """
        rag = await self.get_or_create_collection(collection_name)
        
        # Ensure lightrag is initialized
        if not rag.lightrag:
            await rag._ensure_lightrag_initialized()
        
        # Insert text
        await rag.lightrag.ainsert(
            input=text,
            ids=doc_id,
            **kwargs
        )
        
        return {
            "status": "success",
            "collection": collection_name,
            "doc_id": doc_id
        }
    
    async def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection and its data.
        
        Args:
            collection_name: Name of the collection to delete
            
        Returns:
            True if deleted, False if not found
        """
        if collection_name not in self.collections:
            return False
        
        # Clean up the collection
        rag = self.collections[collection_name]
        if hasattr(rag, 'finalize_storages'):
            await rag.finalize_storages()
        
        # Remove from manager
        del self.collections[collection_name]
        
        logger.info(f"🗑️  Deleted collection: {collection_name}")
        return True
    
    async def get_collection_info(self, collection_name: str) -> Dict[str, Any]:
        """
        Get information about a collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            Collection information dictionary
        """
        if collection_name not in self.collections:
            raise ValueError(f"Collection '{collection_name}' not found")
        
        rag = self.collections[collection_name]
        
        # Get document count (if available)
        doc_count = 0
        if hasattr(rag, 'lightrag') and rag.lightrag:
            try:
                # Try to get document status count
                if hasattr(rag.lightrag, 'doc_status'):
                    # This would require iterating through doc_status
                    pass
            except:
                pass
        
        return {
            "name": collection_name,
            "workspace": rag.lightrag.workspace if rag.lightrag else None,
            "working_dir": rag.config.working_dir if rag.config else None,
            "doc_count": doc_count,
            "initialized": rag.lightrag is not None
        }

