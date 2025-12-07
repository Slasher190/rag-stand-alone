"""
API Collection Wrapper - Adds collection support to LightRAG API

This module extends the LightRAG API to support multiple collections
(physics, math, etc.) with independent knowledge bases.
"""

import os
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Query, BackgroundTasks
from pydantic import BaseModel, Field
from pathlib import Path
import aiofiles
import shutil
from lightrag.utils import logger
from raganything.collection_manager import CollectionManager


class CollectionQueryRequest(BaseModel):
    """Request model for querying with collection support"""
    
    query: str = Field(min_length=3, description="The query text")
    mode: str = Field(default="mix", description="Query mode: local, global, hybrid, naive, mix, bypass")
    collection: Optional[str] = Field(default=None, description="Single collection to query")
    collections: Optional[List[str]] = Field(default=None, description="Multiple collections to query together")
    merge_strategy: str = Field(default="combine", description="How to merge multiple collection results: 'combine' or 'synthesize'")
    top_k: Optional[int] = Field(default=None, ge=1, description="Number of top items to retrieve")
    include_references: bool = Field(default=True, description="Include references in response")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What is quantum mechanics?",
                "collection": "physics",
                "mode": "hybrid"
            }
        }


class CollectionQueryResponse(BaseModel):
    """Response model for collection queries"""
    
    response: str = Field(description="The generated response")
    collection: Optional[str] = Field(default=None, description="Collection that was queried")
    collections: Optional[List[str]] = Field(default=None, description="Collections that were queried")
    references: Optional[List[Dict[str, str]]] = Field(default=None, description="Reference list")


class CollectionListResponse(BaseModel):
    """Response model for listing collections"""
    
    collections: List[str] = Field(description="List of available collection names")
    total: int = Field(description="Total number of collections")


class CollectionInfoResponse(BaseModel):
    """Response model for collection information"""
    
    name: str
    workspace: Optional[str]
    working_dir: Optional[str]
    doc_count: int
    initialized: bool


class CollectionUploadResponse(BaseModel):
    """Response model for collection uploads"""
    
    status: str
    message: str
    collection: str
    file_path: str
    track_id: Optional[str] = None


def create_collection_routes(
    collection_manager: CollectionManager,
    api_key: Optional[str] = None
) -> APIRouter:
    """
    Create API routes with collection support.
    
    Args:
        collection_manager: CollectionManager instance
        api_key: Optional API key for authentication
        
    Returns:
        APIRouter with collection endpoints
    """
    router = APIRouter(prefix="/collections", tags=["collections"])
    
    # Authentication dependency (if needed)
    # combined_auth = get_combined_auth_dependency(api_key) if api_key else None
    
    @router.get("/list")
    async def list_collections():
        """
        List all available collections.
        
        Returns:
            CollectionListResponse with list of collections
        """
        try:
            collections = await collection_manager.list_collections()
            return CollectionListResponse(
                collections=collections,
                total=len(collections)
            )
        except Exception as e:
            logger.error(f"Error listing collections: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.get("/{collection_name}/info")
    async def get_collection_info(collection_name: str):
        """
        Get information about a specific collection.
        
        Args:
            collection_name: Name of the collection
            
        Returns:
            CollectionInfoResponse with collection details
        """
        try:
            info = await collection_manager.get_collection_info(collection_name)
            return CollectionInfoResponse(**info)
        except ValueError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            logger.error(f"Error getting collection info: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/query")
    async def query_with_collection(request: CollectionQueryRequest):
        """
        Query with collection support.
        
        Supports:
        - Single collection query
        - Multiple collection query (with merging)
        - Default collection if none specified
        """
        try:
            # Determine which collections to query
            if request.collections:
                # Query multiple collections
                result = await collection_manager.query_multiple_collections(
                    request.collections,
                    request.query,
                    mode=request.mode,
                    merge_strategy=request.merge_strategy,
                    top_k=request.top_k
                )
                return CollectionQueryResponse(
                    response=result,
                    collections=request.collections
                )
            elif request.collection:
                # Query single collection
                result = await collection_manager.query_collection(
                    request.collection,
                    request.query,
                    mode=request.mode,
                    top_k=request.top_k
                )
                return CollectionQueryResponse(
                    response=result,
                    collection=request.collection
                )
            else:
                # Use default collection
                result = await collection_manager.query_collection(
                    collection_manager.default_collection,
                    request.query,
                    mode=request.mode,
                    top_k=request.top_k
                )
                return CollectionQueryResponse(
                    response=result,
                    collection=collection_manager.default_collection
                )
        except ValueError as e:
            raise HTTPException(status_code=404, detail=str(e))
        except Exception as e:
            logger.error(f"Error querying collection: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/{collection_name}/upload")
    async def upload_to_collection(
        collection_name: str,
        file: UploadFile,
        background_tasks: BackgroundTasks
    ):
        """
        Upload a document to a specific collection.
        
        Args:
            collection_name: Name of the collection
            file: File to upload
            background_tasks: FastAPI background tasks
            
        Returns:
            CollectionUploadResponse with upload status
        """
        try:
            # Get or create collection
            rag = await collection_manager.get_or_create_collection(collection_name)
            
            # Determine input directory for this collection
            input_dir = Path(collection_manager.base_working_dir) / collection_name / "inputs"
            input_dir.mkdir(parents=True, exist_ok=True)
            
            # Save uploaded file
            filename = file.filename or "uploaded_file"
            file_path = input_dir / filename
            
            async with aiofiles.open(file_path, 'wb') as f:
                content = await file.read()
                await f.write(content)
            
            # Process document in background
            if background_tasks:
                background_tasks.add_task(
                    process_collection_document,
                    collection_manager,
                    collection_name,
                    str(file_path)
                )
            
            return CollectionUploadResponse(
                status="success",
                message=f"File uploaded to {collection_name} collection. Processing started.",
                collection=collection_name,
                file_path=str(file_path)
            )
        except Exception as e:
            logger.error(f"Error uploading to collection: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.post("/{collection_name}/text")
    async def insert_text_to_collection(
        collection_name: str,
        text: str = Field(..., min_length=1),
        doc_id: Optional[str] = None
    ):
        """
        Insert text into a specific collection.
        
        Args:
            collection_name: Name of the collection
            text: Text to insert
            doc_id: Optional document ID
            
        Returns:
            Insertion result
        """
        try:
            result = await collection_manager.insert_text_to_collection(
                collection_name,
                text,
                doc_id=doc_id
            )
            return result
        except Exception as e:
            logger.error(f"Error inserting text to collection: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    @router.delete("/{collection_name}")
    async def delete_collection(collection_name: str):
        """
        Delete a collection and its data.
        
        Args:
            collection_name: Name of the collection to delete
            
        Returns:
            Deletion status
        """
        try:
            deleted = await collection_manager.delete_collection(collection_name)
            if deleted:
                return {"status": "success", "message": f"Collection '{collection_name}' deleted"}
            else:
                raise HTTPException(status_code=404, detail=f"Collection '{collection_name}' not found")
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Error deleting collection: {e}")
            raise HTTPException(status_code=500, detail=str(e))
    
    return router


async def process_collection_document(
    collection_manager: CollectionManager,
    collection_name: str,
    file_path: str
):
    """
    Background task to process a document in a collection.
    
    Args:
        collection_manager: CollectionManager instance
        collection_name: Name of the collection
        file_path: Path to the file to process
    """
    try:
        await collection_manager.upload_to_collection(
            collection_name,
            file_path
        )
        logger.info(f"✅ Processed document in collection '{collection_name}': {file_path}")
    except Exception as e:
        logger.error(f"❌ Error processing document in collection '{collection_name}': {e}")

