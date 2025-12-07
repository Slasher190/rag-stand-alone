#!/usr/bin/env python
"""
Standalone FastAPI Server for RAG-Anything
Independent of LightRAG API constraints
"""

import os
import sys
import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Literal
from urllib.parse import unquote
import asyncio
from datetime import datetime
import uuid
import traceback

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Query
from fastapi.responses import StreamingResponse, JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
# Import QueryParam directly from base to avoid None issues
from lightrag.base import QueryParam, DocStatus
import uvicorn

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from raganything import RAGAnything, RAGAnythingConfig
from raganything.utils import logger
from lightrag.utils import generate_track_id
from lightrag.api.routers.document_routes import (
    DocumentManager,
    DeleteDocRequest,
    ClearDocumentsResponse,
    ClearCacheRequest,
    ClearCacheResponse,
    background_delete_documents,
)

# Initialize FastAPI app
app = FastAPI(
    title="RAG-Anything Standalone API",
    description="Standalone RAG system with document processing and querying",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global RAGAnything instance
rag_instance: Optional[RAGAnything] = None


# ========================================
# Model Function Creation
# ========================================

def create_model_functions():
    """Create LLM and embedding functions from environment variables"""
    import os
    from lightrag.utils import EmbeddingFunc, get_env_value
    from lightrag.constants import DEFAULT_LLM_TIMEOUT, DEFAULT_EMBEDDING_TIMEOUT
    
    # Get configuration from environment
    llm_binding = os.getenv("LLM_BINDING", "ollama")
    llm_model = os.getenv("LLM_MODEL", "deepseek-v3.1:671b-cloud")
    llm_host = os.getenv("LLM_BINDING_HOST", "http://localhost:11434")
    llm_api_key = os.getenv("LLM_BINDING_API_KEY", "")
    llm_timeout = get_env_value("LLM_TIMEOUT", DEFAULT_LLM_TIMEOUT, int)
    
    embedding_binding = os.getenv("EMBEDDING_BINDING", "ollama")
    embedding_model = os.getenv("EMBEDDING_MODEL", "bge-m3:latest")
    embedding_host = os.getenv("EMBEDDING_BINDING_HOST", "http://localhost:11434")
    embedding_api_key = os.getenv("EMBEDDING_BINDING_API_KEY", "")
    embedding_dim = get_env_value("EMBEDDING_DIM", 1024, int)
    embedding_timeout = get_env_value("EMBEDDING_TIMEOUT", DEFAULT_EMBEDDING_TIMEOUT, int)
    
    # Create LLM model function
    # Note: LightRAG wraps this with partial() and passes hashing_kv and other kwargs
    # We need to use ollama_model_complete which expects hashing_kv in kwargs
    async def llm_model_func(prompt, system_prompt=None, history_messages=None, hashing_kv=None, **kwargs):
        if llm_binding == "ollama":
            from lightrag.llm.ollama import ollama_model_complete
            
            # ollama_model_complete expects hashing_kv in kwargs with global_config containing llm_model_name
            # If hashing_kv is provided, ensure it has the model name in global_config
            if hashing_kv is not None and hasattr(hashing_kv, "global_config"):
                # Ensure llm_model_name is set in global_config
                if "llm_model_name" not in hashing_kv.global_config:
                    hashing_kv.global_config["llm_model_name"] = llm_model
            elif hashing_kv is None:
                # Create a minimal hashing_kv-like object if not provided
                # This shouldn't happen in normal LightRAG usage, but handle it gracefully
                class MockHashingKV:
                    def __init__(self):
                        self.global_config = {"llm_model_name": llm_model}
                hashing_kv = MockHashingKV()
            
            # Add connection parameters to kwargs
            kwargs.setdefault("host", llm_host)
            if llm_api_key:
                kwargs.setdefault("api_key", llm_api_key)
            kwargs.setdefault("timeout", llm_timeout)
            
            # Pass hashing_kv in kwargs as expected by ollama_model_complete
            kwargs["hashing_kv"] = hashing_kv
            
            return await ollama_model_complete(
                prompt=prompt,
                system_prompt=system_prompt,
                history_messages=history_messages or [],
                **kwargs
            )
        elif llm_binding == "openai":
            from lightrag.llm.openai import openai_complete_if_cache
            return await openai_complete_if_cache(
                model=llm_model,
                prompt=prompt,
                system_prompt=system_prompt,
                history_messages=history_messages or [],
                base_url=llm_host,
                api_key=llm_api_key if llm_api_key else None,
                timeout=llm_timeout,
                **kwargs
            )
        else:
            raise ValueError(f"Unsupported LLM binding: {llm_binding}")
    
    # Create embedding function
    async def embedding_func(texts):
        if embedding_binding == "ollama":
            from lightrag.llm.ollama import ollama_embed
            return await ollama_embed(
                texts=texts,
                embed_model=embedding_model,
                host=embedding_host,
                api_key=embedding_api_key if embedding_api_key else None,
            )
        elif embedding_binding == "openai":
            from lightrag.llm.openai import openai_embed
            return await openai_embed(
                texts=texts,
                model=embedding_model,
                base_url=embedding_host,
                api_key=embedding_api_key if embedding_api_key else None,
            )
        else:
            raise ValueError(f"Unsupported embedding binding: {embedding_binding}")
    
    return llm_model_func, EmbeddingFunc(
        embedding_dim=embedding_dim,
        func=embedding_func
    )


# ========================================
# Request/Response Models
# ========================================

class QueryRequest(BaseModel):
    """Query request model with advanced options"""
    query: str = Field(min_length=1, description="The query text")
    mode: str = Field(default="mix", description="Query mode: local, global, hybrid, naive, mix, bypass")
    top_k: Optional[int] = Field(default=None, ge=1, description="Number of top items to retrieve")
    chunk_top_k: Optional[int] = Field(default=None, ge=1, description="Number of text chunks to retrieve")
    max_entity_tokens: Optional[int] = Field(default=None, ge=1, description="Max tokens for entity context")
    max_relation_tokens: Optional[int] = Field(default=None, ge=1, description="Max tokens for relation context")
    max_total_tokens: Optional[int] = Field(default=None, ge=1, description="Total token budget")
    only_need_context: Optional[bool] = Field(default=None, description="Return only context without response")
    only_need_prompt: Optional[bool] = Field(default=None, description="Return only prompt without response")
    response_type: Optional[str] = Field(default=None, description="Response format: 'Multiple Paragraphs', 'Single Paragraph', 'Bullet Points'")
    conversation_history: Optional[List[Dict[str, Any]]] = Field(default=None, description="Past conversation history")
    user_prompt: Optional[str] = Field(default=None, description="Custom prompt template")
    enable_rerank: Optional[bool] = Field(default=None, description="Enable reranking")
    include_references: bool = Field(default=True, description="Include references in response")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What is machine learning?",
                "mode": "mix",
                "top_k": 5,
                "include_references": True
            }
        }


class QueryResponse(BaseModel):
    """Query response model"""
    response: str
    references: Optional[List[Dict[str, Any]]] = None


class TextInsertRequest(BaseModel):
    """Text insertion request model"""
    text: str = Field(min_length=1, description="Text content to insert")
    doc_id: Optional[str] = Field(default=None, description="Optional document ID")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Optional metadata")


class DocumentUploadResponse(BaseModel):
    """Document upload response model"""
    status: str
    message: str
    track_id: str
    doc_id: Optional[str] = None


class DocumentStatusResponse(BaseModel):
    """Document status response model"""
    track_id: str
    status: str  # pending, processing, processed, failed
    progress: Optional[float] = None
    message: Optional[str] = None
    error: Optional[str] = None


class DocumentListResponse(BaseModel):
    """Document list response model"""
    documents: List[Dict[str, Any]]
    total: int


class DocumentsRequest(BaseModel):
    """Request model for paginated document queries"""
    status_filter: Optional[str] = Field(default=None, description="Filter by document status (pending, processing, processed, failed)")
    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    page_size: int = Field(default=50, ge=10, le=200, description="Number of documents per page (10-200)")
    sort_field: str = Field(default="updated_at", description="Field to sort by (created_at, updated_at, id, file_path)")
    sort_direction: str = Field(default="desc", description="Sort direction (asc or desc)")


class PaginationInfo(BaseModel):
    """Pagination information"""
    page: int
    page_size: int
    total_count: int
    total_pages: int
    has_next: bool
    has_prev: bool


class DocStatusResponse(BaseModel):
    """Document status response with full details"""
    id: str
    content_summary: Optional[str] = None
    content_length: Optional[int] = None
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    track_id: Optional[str] = None
    chunks_count: Optional[int] = None
    error_msg: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    file_path: Optional[str] = None


class PaginatedDocsResponse(BaseModel):
    """Response model for paginated document queries"""
    documents: List[DocStatusResponse]
    pagination: PaginationInfo
    status_counts: Dict[str, int]


# Use DeleteDocRequest from lightrag.api.routers.document_routes instead
# class DocumentDeleteRequest(BaseModel):
#     """Document deletion request model"""
#     doc_id: str = Field(..., description="Document ID to delete")


class DeleteDocByIdResponse(BaseModel):
    """Response model for document deletion operation."""
    status: Literal["deletion_started", "busy", "not_allowed"] = Field(
        description="Status of the deletion operation"
    )
    message: str = Field(description="Message describing the operation result")
    doc_id: str = Field(description="The ID(s) of the document(s) to delete")


class DocumentReprocessRequest(BaseModel):
    """Document reprocessing request model"""
    doc_id: Optional[str] = Field(default=None, description="Specific document ID to reprocess (optional)")
    track_id: Optional[str] = Field(default=None, description="Track ID for reprocessing (optional)")


class EntityUpdateRequest(BaseModel):
    """Entity update request model"""
    entity_name: str = Field(..., description="Entity name")
    updated_data: Dict[str, Any] = Field(..., description="Updated entity data")
    allow_rename: bool = Field(default=False, description="Allow renaming entity")


class EntityCreateRequest(BaseModel):
    """Entity creation request model"""
    entity_name: str = Field(..., description="Entity name")
    entity_data: Dict[str, Any] = Field(..., description="Entity data")


class RelationCreateRequest(BaseModel):
    """Relation creation request model"""
    source_entity: str = Field(..., description="Source entity name")
    target_entity: str = Field(..., description="Target entity name")
    relation_data: Dict[str, Any] = Field(..., description="Relation data")


class RelationUpdateRequest(BaseModel):
    """Relation update request model"""
    source_id: str = Field(..., description="Source entity ID")
    target_id: str = Field(..., description="Target entity ID")
    updated_data: Dict[str, Any] = Field(..., description="Updated relation data")


class EntityMergeRequest(BaseModel):
    """Entity merge request model"""
    entities_to_change: List[str] = Field(..., description="List of entity names to merge and delete", min_length=1)
    entity_to_change_into: str = Field(..., description="Target entity name that will receive all relationships", min_length=1)


class ScanResponse(BaseModel):
    """Scan response model"""
    status: str = Field(..., description="Status of scanning operation")
    message: Optional[str] = Field(default=None, description="Additional message")
    track_id: str = Field(..., description="Tracking ID for monitoring progress")


class ReprocessResponse(BaseModel):
    """Reprocess response model"""
    status: str = Field(..., description="Status of reprocessing operation")
    message: Optional[str] = Field(default=None, description="Additional message")
    track_id: str = Field(..., description="Tracking ID for monitoring progress")


class OllamaChatRequest(BaseModel):
    """Ollama chat request model"""
    model: str = Field(default="lightrag:latest", description="Model name")
    messages: List[Dict[str, str]] = Field(..., description="Chat messages")
    stream: bool = Field(default=False, description="Stream response")


class OllamaGenerateRequest(BaseModel):
    """Ollama generate request model"""
    model: str = Field(default="lightrag:latest", description="Model name")
    prompt: str = Field(..., description="Prompt text")
    stream: bool = Field(default=False, description="Stream response")


# ========================================
# RAG Instance Management
# ========================================

def get_rag_instance() -> RAGAnything:
    """Get or create RAGAnything instance with model functions from environment"""
    global rag_instance
    if rag_instance is None:
        import os
        config = RAGAnythingConfig()
        # Create model functions from environment variables
        llm_model_func, embedding_func = create_model_functions()
        
        # Verify functions are not None
        if llm_model_func is None:
            raise ValueError("create_model_functions() returned None for llm_model_func")
        if embedding_func is None:
            raise ValueError("create_model_functions() returned None for embedding_func")
        
        logger.info(f"Created llm_model_func: {llm_model_func}, embedding_func: {embedding_func}")
        
        # Set LightRAG kwargs with model name
        llm_model = os.getenv("LLM_MODEL", "deepseek-v3.1:671b-cloud")
        lightrag_kwargs = {
            "llm_model_name": llm_model,
        }
        
        rag_instance = RAGAnything(
            config=config,
            llm_model_func=llm_model_func,
            embedding_func=embedding_func,
            lightrag_kwargs=lightrag_kwargs
        )
        logger.info("RAGAnything instance initialized with model functions from environment")
    return rag_instance


async def ensure_lightrag_initialized() -> RAGAnything:
    """Ensure LightRAG is initialized, raise error if it cannot be initialized"""
    rag = get_rag_instance()
    if rag.lightrag is None:
        result = await rag._ensure_lightrag_initialized()
        if not result.get("success", False):
            error_msg = result.get("error", "Unknown error during LightRAG initialization")
            raise HTTPException(
                status_code=503,
                detail=f"LightRAG instance not available: {error_msg}. Please check your configuration and ensure required model functions are set."
            )
    return rag


@app.on_event("startup")
async def startup_event():
    """Initialize RAG instance on startup"""
    try:
        rag = get_rag_instance()
        # Try to initialize LightRAG, but don't fail if it can't be initialized yet
        # (e.g., if model functions aren't configured)
        try:
            await rag._ensure_lightrag_initialized()
            logger.info("LightRAG instance initialized on startup")
        except Exception as e:
            logger.warning(f"LightRAG not initialized on startup (this is OK if model functions aren't configured yet): {e}")
        logger.info("API Server started successfully")
    except Exception as e:
        logger.error(f"Failed to initialize RAG instance: {e}")
        traceback.print_exc()


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global rag_instance
    if rag_instance:
        try:
            rag_instance.close()
            logger.info("RAG instance closed")
        except Exception as e:
            logger.error(f"Error closing RAG instance: {e}")
    rag_instance = None


# ========================================
# Document Management Endpoints
# ========================================

@app.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Upload a document for processing
    
    Supports: PDF, DOCX, PPTX, XLSX, TXT, MD, images, etc.
    """
    try:
        rag = get_rag_instance()
        
        # Generate track_id
        track_id = f"upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        # Save uploaded file temporarily
        upload_dir = Path(rag.config.working_dir) / "uploads"
        upload_dir.mkdir(parents=True, exist_ok=True)
        
        file_path = upload_dir / f"{track_id}_{file.filename}"
        
        # Save file
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Process document in background
        async def process_document():
            try:
                await rag.process_document_complete_lightrag_api(
                    str(file_path),
                    doc_id=track_id
                )
                logger.info(f"Document processed successfully: {file_path.name}")
            except Exception as e:
                logger.error(f"Error processing document {file_path.name}: {e}")
                traceback.print_exc()
        
        background_tasks.add_task(process_document)
        
        return DocumentUploadResponse(
            status="success",
            message="Document uploaded and queued for processing",
            track_id=track_id,
            doc_id=track_id
        )
        
    except Exception as e:
        logger.error(f"Error uploading document: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/text", response_model=DocumentUploadResponse)
async def insert_text(request: TextInsertRequest):
    """
    Insert plain text directly into the RAG system
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        track_id = request.doc_id or f"text_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        # Insert text
        await rag.lightrag.ainsert(
            input=request.text,
            ids=track_id,
            file_paths=request.metadata.get("source", "text_input") if request.metadata else "text_input"
        )
        
        return DocumentUploadResponse(
            status="success",
            message="Text inserted successfully",
            track_id=track_id,
            doc_id=track_id
        )
        
    except Exception as e:
        logger.error(f"Error inserting text: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0)
):
    """
    List all documents with their status
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Get document statuses from LightRAG using get_docs_paginated
        if hasattr(rag.lightrag, 'doc_status'):
            # Convert status string to DocStatus enum if provided
            status_filter = None
            if status:
                try:
                    status_filter = DocStatus(status.lower())
                except ValueError:
                    # Invalid status, ignore filter
                    pass
            
            # get_docs_paginated has max page_size of 200
            # We need to collect enough documents to cover offset + limit
            max_page_size = 200
            needed_docs = offset + limit
            
            # Get total count first
            status_counts = await rag.lightrag.doc_status.get_all_status_counts()
            if status_filter:
                total_count = status_counts.get(status_filter.value, 0)
            else:
                total_count = status_counts.get("all", 0)
            
            # Collect documents from multiple pages if needed
            all_docs_list = []
            current_page = 1
            collected = 0
            
            while collected < needed_docs:
                page_docs, _ = await rag.lightrag.doc_status.get_docs_paginated(
                    status_filter=status_filter,
                    page=current_page,
                    page_size=max_page_size,
                    sort_field="updated_at",
                    sort_direction="desc"
                )
                
                if not page_docs:
                    break
                
                all_docs_list.extend(page_docs)
                collected += len(page_docs)
                
                # If we got fewer than max_page_size, we've reached the end
                if len(page_docs) < max_page_size:
                    break
                
                current_page += 1
                
                # Safety limit to prevent infinite loops
                if current_page > 100:
                    break
            
            # Apply offset and limit to the collected results
            paginated_docs = all_docs_list[offset:offset + limit]
            
            # Convert to response format
            documents = []
            for doc_id, doc_status in paginated_docs:
                # Handle both DocProcessingStatus objects and dicts
                if hasattr(doc_status, 'status'):
                    # It's a DocProcessingStatus object
                    doc_data = {
                        "status": str(doc_status.status),
                        "file_path": getattr(doc_status, 'file_path', ''),
                        "created_at": getattr(doc_status, 'created_at', ''),
                        "updated_at": getattr(doc_status, 'updated_at', ''),
                        "error_msg": getattr(doc_status, 'error_msg', None),
                    }
                else:
                    # It's a dict
                    doc_data = doc_status
                
                documents.append({
                    "id": doc_id,
                    "status": doc_data.get("status", "unknown"),
                    "file_path": doc_data.get("file_path", ""),
                    "created_at": doc_data.get("created_at", ""),
                    "updated_at": doc_data.get("updated_at", ""),
                    "error_msg": doc_data.get("error_msg"),
                })
            
            return DocumentListResponse(
                documents=documents,
                total=total_count
            )
        else:
            return DocumentListResponse(documents=[], total=0)
            
    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents", response_model=ClearDocumentsResponse)
async def clear_documents():
    """
    Clear all documents from the RAG system.
    
    This endpoint deletes all documents, entities, relationships, and files from the system.
    It uses the storage drop methods to properly clean up all data and removes all files
    from the input directory.
    
    Returns:
        ClearDocumentsResponse: A response object containing the status and message.
            - status="success": All documents and files were successfully cleared.
            - status="partial_success": Document clear job exit with some errors.
            - status="busy": Operation could not be completed because the pipeline is busy.
            - status="fail": All storage drop operations failed.
    """
    from lightrag.kg.shared_storage import (
        get_namespace_data,
        get_pipeline_status_lock,
    )
    
    try:
        rag = await ensure_lightrag_initialized()
        
        # Get input directory and document manager
        input_dir = os.getenv("INPUT_DIR", "./inputs")
        workspace = rag.config.workspace if hasattr(rag.config, "workspace") else None
        doc_manager = DocumentManager(input_dir=input_dir, workspace=workspace)
        
        # Get pipeline status and lock
        pipeline_status = await get_namespace_data("pipeline_status")
        pipeline_status_lock = get_pipeline_status_lock()
        
        # Check and set status with lock
        async with pipeline_status_lock:
            if pipeline_status.get("busy", False):
                return ClearDocumentsResponse(
                    status="busy",
                    message="Cannot clear documents while pipeline is busy",
                )
            # Set busy to true
            pipeline_status.update(
                {
                    "busy": True,
                    "job_name": "Clearing Documents",
                    "job_start": datetime.now().isoformat(),
                    "docs": 0,
                    "batchs": 0,
                    "cur_batch": 0,
                    "request_pending": False,
                    "latest_message": "Starting document clearing process",
                }
            )
            # Cleaning history_messages without breaking it as a shared list object
            if "history_messages" in pipeline_status:
                del pipeline_status["history_messages"][:]
                pipeline_status["history_messages"].append("Starting document clearing process")
        
        try:
            # Use drop method to clear all data
            drop_tasks = []
            storages = [
                rag.lightrag.text_chunks,
                rag.lightrag.full_docs,
                rag.lightrag.full_entities,
                rag.lightrag.full_relations,
                rag.lightrag.entity_chunks,
                rag.lightrag.relation_chunks,
                rag.lightrag.entities_vdb,
                rag.lightrag.relationships_vdb,
                rag.lightrag.chunks_vdb,
                rag.lightrag.chunk_entity_relation_graph,
                rag.lightrag.doc_status,
            ]
            
            # Log storage drop start
            if "history_messages" in pipeline_status:
                pipeline_status["history_messages"].append("Starting to drop storage components")
            
            for storage in storages:
                if storage is not None:
                    drop_tasks.append(storage.drop())
            
            # Wait for all drop tasks to complete
            drop_results = await asyncio.gather(*drop_tasks, return_exceptions=True)
            
            # Check for errors and log results
            errors = []
            storage_success_count = 0
            storage_error_count = 0
            
            for i, result in enumerate(drop_results):
                storage_name = storages[i].__class__.__name__
                if isinstance(result, Exception):
                    error_msg = f"Error dropping {storage_name}: {str(result)}"
                    errors.append(error_msg)
                    logger.error(error_msg)
                    storage_error_count += 1
                else:
                    namespace = storages[i].namespace
                    workspace = storages[i].workspace
                    logger.info(f"Successfully dropped {storage_name}: {workspace}/{namespace}")
                    storage_success_count += 1
            
            # Log storage drop results
            if "history_messages" in pipeline_status:
                if storage_error_count > 0:
                    pipeline_status["history_messages"].append(
                        f"Dropped {storage_success_count} storage components with {storage_error_count} errors"
                    )
                else:
                    pipeline_status["history_messages"].append(
                        f"Successfully dropped all {storage_success_count} storage components"
                    )
            
            # If all storage operations failed, return error status
            if storage_success_count == 0 and storage_error_count > 0:
                error_message = "All storage drop operations failed. Aborting document clearing process."
                logger.error(error_message)
                if "history_messages" in pipeline_status:
                    pipeline_status["history_messages"].append(error_message)
                return ClearDocumentsResponse(status="fail", message=error_message)
            
            # Log file deletion start
            if "history_messages" in pipeline_status:
                pipeline_status["history_messages"].append("Starting to delete files in input directory")
            
            # Delete only files in the current directory, preserve files in subdirectories
            deleted_files_count = 0
            file_errors_count = 0
            
            for file_path in doc_manager.input_dir.glob("*"):
                if file_path.is_file():
                    try:
                        file_path.unlink()
                        deleted_files_count += 1
                    except Exception as e:
                        logger.error(f"Error deleting file {file_path}: {str(e)}")
                        file_errors_count += 1
            
            # Log file deletion results
            if "history_messages" in pipeline_status:
                if file_errors_count > 0:
                    pipeline_status["history_messages"].append(
                        f"Deleted {deleted_files_count} files with {file_errors_count} errors"
                    )
                    errors.append(f"Failed to delete {file_errors_count} files")
                else:
                    pipeline_status["history_messages"].append(
                        f"Successfully deleted {deleted_files_count} files"
                    )
            
            # Prepare final result message
            final_message = ""
            if errors:
                final_message = f"Cleared documents with some errors. Deleted {deleted_files_count} files."
                status = "partial_success"
            else:
                final_message = f"All documents cleared successfully. Deleted {deleted_files_count} files."
                status = "success"
            
            # Log final result
            if "history_messages" in pipeline_status:
                pipeline_status["history_messages"].append(final_message)
            
            # Return response based on results
            return ClearDocumentsResponse(status=status, message=final_message)
            
        except Exception as e:
            error_msg = f"Error clearing documents: {str(e)}"
            logger.error(error_msg)
            logger.error(traceback.format_exc())
            if "history_messages" in pipeline_status:
                pipeline_status["history_messages"].append(error_msg)
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            # Reset busy status after completion
            async with pipeline_status_lock:
                pipeline_status["busy"] = False
                completion_msg = "Document clearing process completed"
                pipeline_status["latest_message"] = completion_msg
                if "history_messages" in pipeline_status:
                    pipeline_status["history_messages"].append(completion_msg)
                    
    except Exception as e:
        logger.error(f"Error clearing documents: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/paginated", response_model=PaginatedDocsResponse)
async def get_documents_paginated(request: DocumentsRequest):
    """
    Get documents with pagination support.
    
    This endpoint retrieves documents with pagination, filtering, and sorting capabilities.
    It provides better performance for large document collections by loading only the
    requested page of data.
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        if not hasattr(rag.lightrag, 'doc_status'):
            raise HTTPException(status_code=500, detail="Document status tracking not available")
        
        # Check if get_docs_paginated method exists
        if hasattr(rag.lightrag.doc_status, 'get_docs_paginated'):
            # Convert status_filter string to DocStatus enum if provided
            status_filter_enum = None
            if request.status_filter:
                try:
                    status_filter_enum = DocStatus(request.status_filter.lower())
                except ValueError:
                    # Invalid status, ignore filter
                    status_filter_enum = None
            
            # Use the paginated method if available
            docs_task = rag.lightrag.doc_status.get_docs_paginated(
                status_filter=status_filter_enum,
                page=request.page,
                page_size=request.page_size,
                sort_field=request.sort_field,
                sort_direction=request.sort_direction,
            )
            
            # Get status counts
            if hasattr(rag.lightrag.doc_status, 'get_all_status_counts'):
                status_counts_task = rag.lightrag.doc_status.get_all_status_counts()
                (documents_with_ids, total_count), status_counts = await asyncio.gather(
                    docs_task, status_counts_task
                )
            else:
                # Fallback for status counts
                documents_with_ids, total_count = await docs_task
                status_counts = {}
            
            # Convert documents to response format
            doc_responses = []
            for doc_id, doc in documents_with_ids:
                # Format datetime fields
                created_at = doc.created_at.isoformat() if hasattr(doc.created_at, 'isoformat') else str(doc.created_at) if doc.created_at else None
                updated_at = doc.updated_at.isoformat() if hasattr(doc.updated_at, 'isoformat') else str(doc.updated_at) if doc.updated_at else None
                
                doc_responses.append(
                    DocStatusResponse(
                        id=doc_id,
                        content_summary=getattr(doc, 'content_summary', None),
                        content_length=getattr(doc, 'content_length', None),
                        status=str(getattr(doc, 'status', 'unknown')),
                        created_at=created_at,
                        updated_at=updated_at,
                        track_id=getattr(doc, 'track_id', None),
                        chunks_count=getattr(doc, 'chunks_count', None),
                        error_msg=getattr(doc, 'error_msg', None),
                        metadata=getattr(doc, 'metadata', None),
                        file_path=getattr(doc, 'file_path', None),
                    )
                )
        else:
            # Fallback: use get_all and implement pagination manually
            all_docs = await rag.lightrag.doc_status.get_all()
            
            # Filter by status if provided
            if request.status_filter:
                all_docs = {k: v for k, v in all_docs.items() if v.get("status", "").lower() == request.status_filter.lower()}
            
            # Sort documents
            sorted_items = sorted(
                all_docs.items(),
                key=lambda x: x[1].get(request.sort_field, ""),
                reverse=(request.sort_direction == "desc")
            )
            
            # Paginate
            total_count = len(sorted_items)
            start_idx = (request.page - 1) * request.page_size
            end_idx = start_idx + request.page_size
            paginated_items = sorted_items[start_idx:end_idx]
            
            # Convert to response format
            doc_responses = []
            for doc_id, doc_data in paginated_items:
                doc_responses.append(
                    DocStatusResponse(
                        id=doc_id,
                        content_summary=doc_data.get("content_summary"),
                        content_length=doc_data.get("content_length"),
                        status=doc_data.get("status", "unknown"),
                        created_at=doc_data.get("created_at"),
                        updated_at=doc_data.get("updated_at"),
                        track_id=doc_data.get("track_id"),
                        chunks_count=doc_data.get("chunks_count"),
                        error_msg=doc_data.get("error_msg"),
                        metadata=doc_data.get("metadata"),
                        file_path=doc_data.get("file_path", ""),
                    )
                )
            
            # Get status counts
            if hasattr(rag.lightrag.doc_status, 'get_all_status_counts'):
                status_counts = await rag.lightrag.doc_status.get_all_status_counts()
            else:
                # Fallback: calculate status counts manually
                status_counts = {}
                all_docs_for_counts = await rag.lightrag.doc_status.get_all()
                for doc_data in all_docs_for_counts.values():
                    status = doc_data.get("status", "unknown")
                    status_counts[status] = status_counts.get(status, 0) + 1
        
        # Calculate pagination info
        total_pages = (total_count + request.page_size - 1) // request.page_size
        has_next = request.page < total_pages
        has_prev = request.page > 1
        
        pagination = PaginationInfo(
            page=request.page,
            page_size=request.page_size,
            total_count=total_count,
            total_pages=total_pages,
            has_next=has_next,
            has_prev=has_prev,
        )
        
        return PaginatedDocsResponse(
            documents=doc_responses,
            pagination=pagination,
            status_counts=status_counts,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting paginated documents: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/track_status/{track_id}", response_model=DocumentStatusResponse)
async def get_document_status(track_id: str):
    """
    Get the processing status of a document by track_id
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        if hasattr(rag.lightrag, 'doc_status'):
            doc_data = await rag.lightrag.doc_status.get(track_id)
            
            if doc_data:
                status = doc_data.get("status", "unknown")
                progress = doc_data.get("progress", 0.0) if status == "processing" else (100.0 if status == "processed" else 0.0)
                
                return DocumentStatusResponse(
                    track_id=track_id,
                    status=status,
                    progress=progress,
                    message=doc_data.get("message"),
                    error=doc_data.get("error_msg")
                )
            else:
                raise HTTPException(status_code=404, detail=f"Document with track_id {track_id} not found")
        else:
            raise HTTPException(status_code=500, detail="Document status tracking not available")
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting document status: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/documents/delete_document")
async def delete_document(
    request: DeleteDocRequest,
    background_tasks: BackgroundTasks
):
    """
    Delete documents and all their associated data by their IDs using background processing.
    
    Deletes specific documents and all their associated data, including their status,
    text chunks, vector embeddings, and any related graph data. When requested,
    cached LLM extraction responses are removed after graph deletion/rebuild completes.
    The deletion process runs in the background to avoid blocking the client connection.
    """
    try:
        rag = get_rag_instance()
        rag = await ensure_lightrag_initialized()
        
        # Get input directory from environment or use default
        input_dir = os.getenv("INPUT_DIR", "./inputs")
        workspace = rag.config.workspace if hasattr(rag.config, "workspace") else None
        
        # Get document manager with correct input directory
        doc_manager = DocumentManager(input_dir=input_dir, workspace=workspace)
        
        # Check pipeline status
        from lightrag.kg.shared_storage import get_namespace_data
        pipeline_status = await get_namespace_data("pipeline_status")
        
        # Check if pipeline is busy
        if pipeline_status.get("busy", False):
            return DeleteDocByIdResponse(
                status="busy",
                message="Cannot delete documents while pipeline is busy",
                doc_id=", ".join(request.doc_ids),
            )
        
        # Add deletion task to background tasks
        background_tasks.add_task(
            background_delete_documents,
            rag.lightrag,
            doc_manager,
            request.doc_ids,
            request.delete_file,
            request.delete_llm_cache,
        )
        
        return DeleteDocByIdResponse(
            status="deletion_started",
            message=f"Document deletion for {len(request.doc_ids)} documents has been initiated. Processing will continue in background.",
            doc_id=", ".join(request.doc_ids),
        )
            
    except Exception as e:
        logger.error(f"Error deleting document: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/reprocess")
async def reprocess_document(request: DocumentReprocessRequest, background_tasks: BackgroundTasks):
    """
    Reprocess a failed document
    """
    try:
        rag = get_rag_instance()
        
        # Reprocess document in background
        async def reprocess():
            try:
                rag = await ensure_lightrag_initialized()
                
                if request.doc_id:
                    # Reprocess specific document
                    await rag.lightrag.apipeline_reprocess_failed_documents(doc_id=request.doc_id)
                elif request.track_id:
                    # Reprocess by track_id
                    await rag.lightrag.apipeline_reprocess_failed_documents(track_id=request.track_id)
                else:
                    # Reprocess all failed documents
                    await rag.lightrag.apipeline_reprocess_failed_documents()
                logger.info("Document reprocessing completed")
            except Exception as e:
                logger.error(f"Error reprocessing document: {e}")
        
        background_tasks.add_task(reprocess)
        
        return {
            "status": "reprocessing_started",
            "message": "Document reprocessing initiated in background",
            "track_id": request.track_id or request.doc_id or "all_failed"
        }
        
    except Exception as e:
        logger.error(f"Error initiating reprocessing: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/scan", response_model=ScanResponse)
async def scan_for_new_documents(background_tasks: BackgroundTasks):
    """
    Trigger the scanning process for new documents.
    
    This endpoint initiates a background task that scans the input directory for new documents
    and processes them.
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Generate track_id with "scan" prefix for scanning operation
        track_id = generate_track_id("scan")
        
        # Get input directory from environment or config
        input_dir = os.getenv("INPUT_DIR", "./inputs")
        doc_manager = DocumentManager(input_dir=input_dir)
        
        # Background task to scan and process documents
        async def run_scanning_process():
            try:
                new_files = doc_manager.scan_directory_for_new_files()
                total_files = len(new_files)
                logger.info(f"Found {total_files} files to index.")
                
                if new_files:
                    # Check for files with PROCESSED status and filter them out
                    valid_files = []
                    processed_files = []
                    
                    for file_path in new_files:
                        filename = file_path.name
                        existing_doc_data = await rag.lightrag.doc_status.get_doc_by_file_path(filename)
                        
                        if existing_doc_data and existing_doc_data.get("status") == "processed":
                            processed_files.append(filename)
                            logger.warning(f"Skipping already processed file: {filename}")
                        else:
                            valid_files.append(file_path)
                    
                    # Process valid files
                    if valid_files:
                        # Use LightRAG's pipeline to process files
                        for file_path in valid_files:
                            try:
                                await rag.lightrag.apipeline_enqueue_documents(
                                    file_paths=[str(file_path)],
                                    track_id=track_id
                                )
                            except Exception as e:
                                logger.error(f"Error enqueueing {file_path}: {e}")
                        
                        logger.info(f"Scanning process completed: {len(valid_files)} files processed, {len(processed_files)} skipped.")
                    else:
                        logger.info("No files to process after filtering already processed files.")
                else:
                    # No new files, check if there are any documents in the queue
                    logger.info("No upload file found, check if there are any documents in the queue...")
                    await rag.lightrag.apipeline_process_enqueue_documents()
                    
            except Exception as e:
                logger.error(f"Error during scanning process: {e}")
                traceback.print_exc()
        
        # Start the scanning process in the background
        background_tasks.add_task(run_scanning_process)
        
        return ScanResponse(
            status="scanning_started",
            message="Scanning process has been initiated in the background",
            track_id=track_id,
        )
        
    except Exception as e:
        logger.error(f"Error initiating scan: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/reprocess_failed", response_model=ReprocessResponse)
async def reprocess_failed_documents(background_tasks: BackgroundTasks):
    """
    Reprocess failed and pending documents.
    
    This endpoint triggers the document processing pipeline which automatically
    picks up and reprocesses documents in the following statuses:
    - FAILED: Documents that failed during previous processing attempts
    - PENDING: Documents waiting to be processed
    - PROCESSING: Documents with abnormally terminated processing (e.g., server crashes)
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Generate track_id with "retry" prefix for retry operation
        track_id = generate_track_id("retry")
        
        # Start the reprocessing in the background
        async def reprocess_failed():
            try:
                await rag.lightrag.apipeline_process_enqueue_documents()
                logger.info(f"Reprocessing of failed documents completed with track_id: {track_id}")
            except Exception as e:
                logger.error(f"Error reprocessing failed documents: {e}")
        
        background_tasks.add_task(reprocess_failed)
        
        return ReprocessResponse(
            status="reprocessing_started",
            message="Reprocessing of failed documents has been initiated in background",
            track_id=track_id,
        )
        
    except Exception as e:
        logger.error(f"Error initiating reprocessing of failed documents: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/documents/clear_cache", response_model=ClearCacheResponse)
async def clear_cache(request: ClearCacheRequest = ClearCacheRequest()):
    """
    Clear all cache data from the LLM response cache storage.
    
    This endpoint clears all cached LLM responses regardless of mode.
    The request body is accepted for API compatibility but is ignored.
    
    Args:
        request (ClearCacheRequest): The request body (ignored for compatibility).
    
    Returns:
        ClearCacheResponse: A response object containing the status and message.
    
    Raises:
        HTTPException: If an error occurs during cache clearing (500).
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Call the aclear_cache method (no modes parameter)
        await rag.lightrag.aclear_cache()
        
        # Prepare success message
        message = "Successfully cleared all cache"
        
        return ClearCacheResponse(status="success", message=message)
    except Exception as e:
        logger.error(f"Error clearing cache: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/{doc_id}/mineru/extraction")
async def get_mineru_extraction(doc_id: str):
    """
    Get MinerU extraction results for a document.
    
    Returns bounding boxes, extracted text, and related files.
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Get document status to find file path
        if not hasattr(rag.lightrag, 'doc_status'):
            raise HTTPException(status_code=404, detail="Document status storage not available")
        
        # URL decode the doc_id in case it's encoded
        doc_id = unquote(doc_id)
        
        doc_data = await rag.lightrag.doc_status.get_by_id(doc_id)
        if not doc_data:
            # Try to find by searching all documents
            # Get a sample to see what IDs exist
            try:
                sample_docs, _ = await rag.lightrag.doc_status.get_docs_paginated(
                    status_filter=None,
                    page=1,
                    page_size=10
                )
                available_ids = [did for did, _ in sample_docs]
                logger.warning(f"Document {doc_id} not found. Available IDs (sample): {available_ids[:3]}")
            except:
                pass
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        
        file_path = doc_data.get("file_path", "")
        if not file_path:
            raise HTTPException(status_code=404, detail="File path not found for document")
        
        logger.info(f"Found document with file_path: {file_path}")
        
        # Find MinerU output directory
        # Output structure: output/{track_id}_{filename}/auto/
        track_id = doc_data.get("track_id", "")
        
        # If track_id is not in doc_data, try to extract it from file_path
        # Format: upload_TIMESTAMP_HASH_filename.pdf -> track_id might be upload_TIMESTAMP_HASH
        if not track_id:
            file_name = Path(file_path).name
            # Try to extract track_id pattern from filename
            # Pattern: upload_YYYYMMDD_HHMMSS_hash_filename
            if file_name.startswith("upload_"):
                parts = file_name.split("_", 3)  # Split into: upload, YYYYMMDD, HHMMSS, hash_filename
                if len(parts) >= 3:
                    # Try: upload_YYYYMMDD_HHMMSS_hash
                    potential_track_id = "_".join(parts[:3])
                    track_id = potential_track_id
        
        # Search for output directory - try multiple patterns
        output_base = Path(rag.config.working_dir) / "output"
        output_dirs = []
        
        # First try with track_id if we have it
        if track_id:
            output_dirs = list(output_base.glob(f"{track_id}_*"))
        
        # Also try searching by filename
        if not output_dirs:
            file_name = Path(file_path).name
            # Try exact filename match
            output_dirs = list(output_base.glob(f"*{file_name}*"))
            # Also try without extension
            file_stem = Path(file_path).stem
            if not output_dirs:
                output_dirs = list(output_base.glob(f"*{file_stem}*"))
        
        # Try searching all subdirectories for any match
        if not output_dirs:
            file_name = Path(file_path).name
            for subdir in output_base.iterdir():
                if subdir.is_dir():
                    # Check if filename appears in directory name
                    if file_name in subdir.name or Path(file_name).stem in subdir.name:
                        output_dirs = [subdir]
                        break
                    # Also check if track_id appears in directory name
                    if track_id and track_id in subdir.name:
                        output_dirs = [subdir]
                        break
        
        if not output_dirs:
            # List available output directories for debugging
            available_dirs = [d.name for d in output_base.iterdir() if d.is_dir()][:5]
            logger.error(f"MinerU output not found. File: {file_path}, Track ID: {track_id}, Available dirs: {available_dirs}")
            raise HTTPException(
                status_code=404, 
                detail=f"MinerU extraction output not found. Searched in: {output_base}. Available dirs (sample): {available_dirs}"
            )
        
        logger.info(f"Found MinerU output directory: {output_dirs[0].name}")
        output_dir = output_dirs[0] / "auto"
        if not output_dir.exists():
            # Try without auto subdirectory
            output_dir = output_dirs[0]
            if not output_dir.exists():
                raise HTTPException(status_code=404, detail="MinerU output directory not found")
        
        # Find output files - try multiple naming patterns
        file_stem = Path(file_path).stem
        # Remove track_id prefix if present
        if file_stem.startswith(track_id):
            file_stem = file_stem[len(track_id)+1:] if len(file_stem) > len(track_id) else file_stem
        
        # Try different file name patterns
        possible_stems = [file_stem, f"{track_id}_{file_stem}", Path(file_path).name]
        
        middle_json = None
        content_list_json = None
        markdown_file = None
        layout_pdf = None
        span_pdf = None
        origin_pdf = None
        
        for stem in possible_stems:
            if not middle_json:
                middle_json = output_dir / f"{stem}_middle.json"
                if not middle_json.exists():
                    middle_json = None
            if not content_list_json:
                content_list_json = output_dir / f"{stem}_content_list.json"
                if not content_list_json.exists():
                    content_list_json = None
            if not markdown_file:
                markdown_file = output_dir / f"{stem}.md"
                if not markdown_file.exists():
                    markdown_file = None
            if not layout_pdf:
                layout_pdf = output_dir / f"{stem}_layout.pdf"
                if not layout_pdf.exists():
                    layout_pdf = None
            if not span_pdf:
                span_pdf = output_dir / f"{stem}_span.pdf"
                if not span_pdf.exists():
                    span_pdf = None
            if not origin_pdf:
                origin_pdf = output_dir / f"{stem}_origin.pdf"
                if not origin_pdf.exists():
                    origin_pdf = None
        
        images_dir = output_dir / "images"
        
        result = {
            "doc_id": doc_id,
            "track_id": track_id,
            "file_path": file_path,
            "files": {}
        }
        
        # Read middle.json (detailed bounding boxes)
        if middle_json.exists():
            with open(middle_json, 'r', encoding='utf-8') as f:
                result["files"]["middle_json"] = json.load(f)
        
        # Read content_list.json (simplified content)
        if content_list_json.exists():
            with open(content_list_json, 'r', encoding='utf-8') as f:
                result["files"]["content_list"] = json.load(f)
        
        # Read markdown
        if markdown_file.exists():
            with open(markdown_file, 'r', encoding='utf-8') as f:
                result["files"]["markdown"] = f.read()
        
        # Check for PDF files
        result["files"]["pdfs"] = {}
        working_dir_path = Path(rag.config.working_dir).resolve()
        if layout_pdf and layout_pdf.exists():
            result["files"]["pdfs"]["layout"] = str(layout_pdf.resolve().relative_to(working_dir_path))
        if span_pdf and span_pdf.exists():
            result["files"]["pdfs"]["span"] = str(span_pdf.resolve().relative_to(working_dir_path))
        if origin_pdf and origin_pdf.exists():
            result["files"]["pdfs"]["origin"] = str(origin_pdf.resolve().relative_to(working_dir_path))
        
        # List images
        result["files"]["images"] = []
        if images_dir.exists():
            result["files"]["images"] = [
                str(img.resolve().relative_to(working_dir_path))
                for img in images_dir.glob("*.jpg")
            ] + [
                str(img.resolve().relative_to(working_dir_path))
                for img in images_dir.glob("*.png")
            ]
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting MinerU extraction: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/documents/{doc_id}/mineru/progress")
async def get_mineru_progress(doc_id: str):
    """
    Get MinerU extraction progress for a document.
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Get document status
        if not hasattr(rag.lightrag, 'doc_status'):
            raise HTTPException(status_code=404, detail="Document status storage not available")
        
        # URL decode the doc_id in case it's encoded
        doc_id = unquote(doc_id)
        
        doc_data = await rag.lightrag.doc_status.get_by_id(doc_id)
        if not doc_data:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        
        status = doc_data.get("status", "unknown")
        track_id = doc_data.get("track_id", "")
        
        # Check if output exists
        has_output = False
        if track_id:
            output_base = Path(rag.config.working_dir) / "output"
            output_dirs = list(output_base.glob(f"{track_id}_*"))
            if output_dirs:
                output_dir = output_dirs[0] / "auto"
                has_output = output_dir.exists()
        
        return {
            "doc_id": doc_id,
            "status": status,
            "has_extraction": has_output,
            "progress": 100 if has_output else (50 if status == "processing" else 0)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting MinerU progress: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/files/{file_path:path}")
async def serve_file(file_path: str):
    """
    Serve files from the working directory (PDFs, images, etc.)
    """
    try:
        rag = await ensure_lightrag_initialized()
        file_full_path = Path(rag.config.working_dir) / file_path
        
        # Security check - ensure file is within working directory
        if not str(file_full_path.resolve()).startswith(str(Path(rag.config.working_dir).resolve())):
            raise HTTPException(status_code=403, detail="Access denied")
        
        if not file_full_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        from fastapi.responses import FileResponse
        return FileResponse(
            path=file_full_path,
            media_type="application/octet-stream"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error serving file: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# Query Endpoints
# ========================================

@app.post("/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """
    Query the RAG system with advanced options
    
    Modes:
    - local: Local entity relationships
    - global: Global graph structure
    - hybrid: Combines local and global
    - naive: Simple vector search
    - mix: Intelligent mixing (recommended)
    - bypass: Direct LLM without RAG
    
    Advanced Options:
    - only_need_context: Return only retrieved context
    - only_need_prompt: Return only generated prompt
    - response_type: Format response (Multiple Paragraphs, Bullet Points, etc.)
    - conversation_history: Maintain conversation context
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Build query parameters
        query_params = {
            "query": request.query,
            "mode": request.mode,
        }
        
        # Add optional parameters
        if request.top_k is not None:
            query_params["top_k"] = request.top_k
        if request.chunk_top_k is not None:
            query_params["chunk_top_k"] = request.chunk_top_k
        if request.max_entity_tokens is not None:
            query_params["max_entity_tokens"] = request.max_entity_tokens
        if request.max_relation_tokens is not None:
            query_params["max_relation_tokens"] = request.max_relation_tokens
        if request.max_total_tokens is not None:
            query_params["max_total_tokens"] = request.max_total_tokens
        if request.only_need_context is not None:
            query_params["only_need_context"] = request.only_need_context
        if request.only_need_prompt is not None:
            query_params["only_need_prompt"] = request.only_need_prompt
        if request.response_type is not None:
            query_params["response_type"] = request.response_type
        if request.conversation_history is not None:
            query_params["conversation_history"] = request.conversation_history
        if request.user_prompt is not None:
            query_params["user_prompt"] = request.user_prompt
        if request.enable_rerank is not None:
            query_params["enable_rerank"] = request.enable_rerank
        
        query_params["include_references"] = request.include_references
        
        # Query using RAGAnything's query method
        # aquery returns str, not dict
        result = await rag.aquery(**query_params)
        
        # Handle string response
        if isinstance(result, str):
            response_text = result
        else:
            # If it's an AsyncIterator, collect it (shouldn't happen in non-streaming)
            response_text = ""
            async for chunk in result:
                response_text += chunk
        
        # For references, we need to use aquery_data if available
        references = None
        if request.include_references and hasattr(rag.lightrag, 'aquery_data'):
            try:
                query_param = QueryParam(mode=request.mode, **{k: v for k, v in query_params.items() if k not in ['query', 'include_references']})
                data_result = await rag.lightrag.aquery_data(request.query, param=query_param)
                references = data_result.get("references", [])
            except Exception as e:
                logger.warning(f"Could not get references: {e}")
        
        return QueryResponse(
            response=response_text,
            references=references
        )
        
    except Exception as e:
        logger.error(f"Error querying: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/query/stream")
async def query_stream(request: QueryRequest):
    """
    Stream query responses in real-time
    """
    async def generate():
        try:
            rag = await ensure_lightrag_initialized()
            
            # Verify RAGAnything instance
            if rag is None:
                error_msg = "RAGAnything instance is None"
                logger.error(error_msg)
                yield f'{{"error": "{error_msg}"}}\n'
                return
            
            # Verify LightRAG is initialized
            if rag.lightrag is None:
                error_msg = "LightRAG instance is None"
                logger.error(error_msg)
                yield f'{{"error": "{error_msg}"}}\n'
                return
            
            # Verify aquery method exists
            if not hasattr(rag, 'aquery') or rag.aquery is None:
                error_msg = "RAGAnything.aquery method is not available"
                logger.error(error_msg)
                yield f'{{"error": "{error_msg}"}}\n'
                return
            
            # Build query parameters
            query_params = {
                "query": request.query,
                "mode": request.mode,
            }
            
            # Add optional parameters
            if request.top_k is not None:
                query_params["top_k"] = request.top_k
            if request.chunk_top_k is not None:
                query_params["chunk_top_k"] = request.chunk_top_k
            if request.max_entity_tokens is not None:
                query_params["max_entity_tokens"] = request.max_entity_tokens
            if request.max_relation_tokens is not None:
                query_params["max_relation_tokens"] = request.max_relation_tokens
            if request.max_total_tokens is not None:
                query_params["max_total_tokens"] = request.max_total_tokens
            if request.only_need_context is not None:
                query_params["only_need_context"] = request.only_need_context
            if request.only_need_prompt is not None:
                query_params["only_need_prompt"] = request.only_need_prompt
            if request.response_type is not None:
                query_params["response_type"] = request.response_type
            if request.conversation_history is not None:
                query_params["conversation_history"] = request.conversation_history
            if request.user_prompt is not None:
                query_params["user_prompt"] = request.user_prompt
            if request.enable_rerank is not None:
                query_params["enable_rerank"] = request.enable_rerank
            
            query_params["include_references"] = False  # Don't include references in streaming
            
            # Query using RAGAnything's query method
            # aquery returns str (RAGAnything wraps LightRAG's aquery which can return str | AsyncIterator)
            result = await rag.aquery(**query_params)
            
            # Handle None result (error case)
            if result is None:
                error_msg = "Query returned None - check logs for errors"
                logger.error(error_msg)
                yield f'{{"error": "{error_msg}"}}\n'
                return
            
            # RAGAnything's aquery always returns str, so we need to stream it in chunks
            if isinstance(result, str):
                response_text = result
            elif hasattr(result, '__aiter__'):
                # If somehow we got an AsyncIterator, collect it first
                response_text = ""
                async for chunk in result:
                    response_text += chunk
            else:
                # Unknown type, convert to string
                response_text = str(result) if result else ""
            
            # Stream response in chunks
            chunk_size = 50
            for i in range(0, len(response_text), chunk_size):
                chunk = response_text[i:i+chunk_size]
                # Escape JSON special characters
                chunk_escaped = chunk.replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r')
                yield f'{{"response": "{chunk_escaped}"}}\n'
            
            # Send final done signal
            yield '{"done": true}\n'
            
        except Exception as e:
            logger.error(f"Error in streaming query: {e}")
            import traceback
            traceback.print_exc()
            error_msg = str(e).replace('"', '\\"').replace('\n', ' ')
            yield f'{{"error": "{error_msg}"}}\n'
    
    return StreamingResponse(
        generate(),
        media_type="application/json",
        headers={"Cache-Control": "no-cache", "Connection": "keep-alive"}
    )


# ========================================
# Graph Management Endpoints
# ========================================

@app.get("/graph/label/list")
async def get_graph_labels():
    """Get all graph labels"""
    try:
        rag = await ensure_lightrag_initialized()
        return await rag.lightrag.get_graph_labels()
    except Exception as e:
        logger.error(f"Error getting graph labels: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/label/popular")
async def get_popular_labels(
    limit: int = Query(300, ge=1, le=1000, description="Maximum number of popular labels to return")
):
    """Get popular labels by node degree (most connected entities)"""
    try:
        rag = await ensure_lightrag_initialized()
        return await rag.lightrag.chunk_entity_relation_graph.get_popular_labels(limit)
    except Exception as e:
        logger.error(f"Error getting popular labels: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/label/search")
async def search_labels(
    q: str = Query(..., description="Search query string"),
    limit: int = Query(50, ge=1, le=100, description="Maximum number of search results to return")
):
    """Search labels with fuzzy matching"""
    try:
        rag = await ensure_lightrag_initialized()
        return await rag.lightrag.chunk_entity_relation_graph.search_labels(q, limit)
    except Exception as e:
        logger.error(f"Error searching labels with query '{q}': {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/entity/exists")
async def check_entity_exists(
    name: str = Query(..., description="Entity name to check")
):
    """Check if an entity with the given name exists in the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        exists = await rag.lightrag.chunk_entity_relation_graph.has_node(name)
        return {"exists": exists}
    except Exception as e:
        logger.error(f"Error checking entity existence for '{name}': {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/entity/list")
async def list_entities(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of entities to return")
):
    """List all entities in the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        entities = await rag.lightrag.chunk_entity_relation_graph.get_all_nodes()
        return {"entities": list(entities.keys())[:limit], "total": len(entities)}
    except Exception as e:
        logger.error(f"Error listing entities: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/entity/{entity_name}")
async def get_entity(entity_name: str):
    """Get entity details"""
    try:
        rag = await ensure_lightrag_initialized()
        entity_data = await rag.lightrag.chunk_entity_relation_graph.get_node(entity_name)
        if entity_data:
            return {"entity_name": entity_name, "data": entity_data}
        else:
            raise HTTPException(status_code=404, detail=f"Entity '{entity_name}' not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting entity: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/graph/entity/create")
async def create_entity(request: EntityCreateRequest):
    """Create a new entity in the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        result = await rag.lightrag.acreate_entity(
            entity_name=request.entity_name,
            entity_data=request.entity_data
        )
        return {
            "status": "success",
            "message": f"Entity '{request.entity_name}' created successfully",
            "data": result
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error creating entity: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/graph/entity/edit")
async def update_entity(request: EntityUpdateRequest):
    """Update an entity in the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        result = await rag.lightrag.aedit_entity(
            entity_name=request.entity_name,
            updated_data=request.updated_data,
            allow_rename=request.allow_rename
        )
        return {
            "status": "success",
            "message": "Entity updated successfully",
            "data": result
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error updating entity: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/graph/entity/{entity_name}")
async def delete_entity(entity_name: str):
    """Delete an entity from the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        await rag.lightrag.adelete_entity(entity_name)
        return {
            "status": "success",
            "message": f"Entity '{entity_name}' deleted successfully"
        }
    except Exception as e:
        logger.error(f"Error deleting entity: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph/relation/list")
async def list_relations(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of relations to return")
):
    """List all relations in the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        relations = await rag.lightrag.chunk_entity_relation_graph.get_all_edges()
        return {"relations": list(relations)[:limit], "total": len(relations)}
    except Exception as e:
        logger.error(f"Error listing relations: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/graph/relation/create")
async def create_relation(request: RelationCreateRequest):
    """Create a new relation between entities"""
    try:
        rag = await ensure_lightrag_initialized()
        result = await rag.lightrag.acreate_relation(
            source_entity=request.source_entity,
            target_entity=request.target_entity,
            relation_data=request.relation_data
        )
        return {
            "status": "success",
            "message": f"Relation created successfully between '{request.source_entity}' and '{request.target_entity}'",
            "data": result
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error creating relation: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/graph/relation/edit")
async def update_relation(request: RelationUpdateRequest):
    """Update a relation's properties in the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        result = await rag.lightrag.aedit_relation(
            source_entity=request.source_id,
            target_entity=request.target_id,
            updated_data=request.updated_data
        )
        return {
            "status": "success",
            "message": "Relation updated successfully",
            "data": result
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error updating relation: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/graph/relation/{source_id}/{target_id}")
async def delete_relation(source_id: str, target_id: str):
    """Delete a relation from the knowledge graph"""
    try:
        rag = await ensure_lightrag_initialized()
        await rag.lightrag.adelete_relation(source_id, target_id)
        return {
            "status": "success",
            "message": f"Relation between '{source_id}' and '{target_id}' deleted successfully"
        }
    except Exception as e:
        logger.error(f"Error deleting relation: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/graph/entities/merge")
async def merge_entities(request: EntityMergeRequest):
    """
    Merge multiple entities into a single entity, preserving all relationships.
    
    This endpoint consolidates duplicate or misspelled entities while preserving the entire
    graph structure. It's particularly useful for cleaning up knowledge graphs after document
    processing or correcting entity name variations.
    """
    try:
        rag = await ensure_lightrag_initialized()
        result = await rag.lightrag.amerge_entities(
            source_entities=request.entities_to_change,
            target_entity=request.entity_to_change_into
        )
        return {
            "status": "success",
            "message": f"Successfully merged {len(request.entities_to_change)} entities into '{request.entity_to_change_into}'",
            "data": result
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        logger.error(f"Error merging entities: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graphs")
async def get_knowledge_graph(
    label: str = Query(..., description="Label to get knowledge graph for"),
    max_depth: int = Query(3, ge=1, description="Maximum depth of graph"),
    max_nodes: int = Query(1000, ge=1, description="Maximum nodes to return")
):
    """Get knowledge graph visualization data"""
    try:
        rag = await ensure_lightrag_initialized()
        graph_data = await rag.lightrag.get_knowledge_graph(
            node_label=label,
            max_depth=max_depth,
            max_nodes=max_nodes
        )
        return graph_data
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting knowledge graph: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ========================================
# Ollama Emulation API
# ========================================

@app.post("/api/chat")
async def ollama_chat(request: OllamaChatRequest):
    """
    Ollama-compatible chat endpoint
    
    This endpoint emulates Ollama's API format for compatibility.
    The model name is ignored - it always uses the configured LLM.
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Extract query from messages
        if not request.messages:
            raise HTTPException(status_code=400, detail="Messages list cannot be empty")
        
        # Get the last user message
        user_message = None
        for msg in reversed(request.messages):
            if msg.get("role") == "user":
                user_message = msg.get("content", "")
                break
        
        if not user_message:
            raise HTTPException(status_code=400, detail="No user message found")
        
        # Parse query mode from message (e.g., "/local query text")
        query_text = user_message
        mode = "mix"
        if query_text.startswith("/local "):
            mode = "local"
            query_text = query_text[7:]
        elif query_text.startswith("/global "):
            mode = "global"
            query_text = query_text[8:]
        elif query_text.startswith("/hybrid "):
            mode = "hybrid"
            query_text = query_text[8:]
        elif query_text.startswith("/naive "):
            mode = "naive"
            query_text = query_text[7:]
        elif query_text.startswith("/mix "):
            mode = "mix"
            query_text = query_text[5:]
        elif query_text.startswith("/bypass "):
            mode = "bypass"
            query_text = query_text[8:]
        
        # Query the RAG system
        result = await rag.aquery(query=query_text.strip(), mode=mode)
        response_text = result.get("response", "")
        
        # Return Ollama-compatible response
        return {
            "model": "lightrag:latest",
            "created_at": datetime.now().isoformat(),
            "message": {
                "role": "assistant",
                "content": response_text
            },
            "done": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in Ollama chat: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/generate")
async def ollama_generate(request: OllamaGenerateRequest):
    """
    Ollama-compatible generate endpoint
    
    This bypasses RAG and directly uses the underlying LLM.
    """
    try:
        rag = await ensure_lightrag_initialized()
        
        # Use LLM directly (bypass RAG)
        if not rag.lightrag.llm_model_func:
            raise HTTPException(status_code=500, detail="LLM model not configured")
        
        # Generate response directly from LLM
        response = await rag.lightrag.llm_model_func(request.prompt)
        
        # Return Ollama-compatible response
        return {
            "model": "lightrag:latest",
            "created_at": datetime.now().isoformat(),
            "response": response,
            "done": True
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in Ollama generate: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tags")
async def ollama_tags():
    """List available models (Ollama format)"""
    from datetime import datetime
    return {
        "models": [
            {
                "name": "lightrag:latest",
                "model": "lightrag:latest",
                "size": 7365960935,
                "digest": "sha256:lightrag",
                "modified_at": datetime.now().isoformat(),
                "details": {
                    "parent_model": "",
                    "format": "gguf",
                    "family": "lightrag",
                    "families": ["lightrag"],
                    "parameter_size": "13B",
                    "quantization_level": "Q4_0"
                }
            }
        ]
    }


@app.get("/api/version")
async def ollama_version():
    """Get Ollama version information"""
    return {"version": "0.9.3"}


# ========================================
# Health Check
# ========================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "RAG-Anything Standalone API",
        "version": "2.0.0"
    }


# ========================================
# Web UI Support
# ========================================

@app.get("/")
async def root():
    """Redirect root to webui"""
    return RedirectResponse(url="/webui")




# Mount WebUI static files
webui_dir = Path(__file__).parent.parent / "lightrag" / "api" / "webui"
if webui_dir.exists() and (webui_dir / "index.html").exists():
    app.mount(
        "/webui",
        StaticFiles(directory=str(webui_dir), html=True),
        name="webui"
    )
    logger.info(f"WebUI mounted at /webui from {webui_dir}")
else:
    logger.warning(f"WebUI directory not found at {webui_dir}, skipping WebUI mount")


# ========================================
# Main Entry Point
# ========================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="RAG-Anything Standalone API Server")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    parser.add_argument("--port", type=int, default=9621, help="Port to bind to")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload")
    
    args = parser.parse_args()
    
    uvicorn.run(
        "api_server.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info"
    )

