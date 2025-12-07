#!/usr/bin/env python
"""
Standalone MinerU API Server
Separate from LightRAG - dedicated MinerU processing endpoints
"""

import os
import sys
import json
import uuid
import asyncio
import traceback
import zipfile
import io
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
from urllib.parse import unquote

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse, Response
from pydantic import BaseModel
import logging

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from raganything.parser import MineruParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="MinerU API",
    version="1.0.0",
    description="Standalone MinerU document processing API - separate from LightRAG",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global storage for processing status
processing_status: Dict[str, Dict[str, Any]] = {}

# Default output directory
DEFAULT_OUTPUT_DIR = Path("./mineru_output")


class MinerUConfig(BaseModel):
    """MinerU processing configuration"""
    method: str = "auto"  # auto, ocr, txt
    lang: Optional[str] = None
    backend: Optional[str] = None
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    formula: bool = True
    table: bool = True
    device: Optional[str] = None  # cpu, cuda, etc.
    source: Optional[str] = None
    vlm_url: Optional[str] = None


class ProcessingStatus(BaseModel):
    """Processing status response"""
    task_id: str
    status: str  # pending, processing, completed, failed
    progress: float  # 0-100
    message: str
    output_dir: Optional[str] = None
    error: Optional[str] = None


def get_output_dir(task_id: str) -> Path:
    """Get output directory for a task"""
    return DEFAULT_OUTPUT_DIR / task_id


async def process_file_with_mineru(
    task_id: str,
    input_file: Path,
    output_dir: Path,
    config: MinerUConfig
):
    """Process file with MinerU in background"""
    try:
        processing_status[task_id]["status"] = "processing"
        processing_status[task_id]["progress"] = 10.0
        processing_status[task_id]["message"] = "Initializing MinerU parser..."
        
        parser = MineruParser()
        
        # Check if MinerU is installed
        if not parser.check_installation():
            raise Exception("MinerU is not installed. Please install it first: pip install mineru[core]")
        
        processing_status[task_id]["progress"] = 20.0
        processing_status[task_id]["message"] = "Starting MinerU processing..."
        
        # Validate language code before running
        valid_languages = [
            'ch', 'ch_server', 'ch_lite', 'en', 'korean', 'japan', 
            'chinese_cht', 'ta', 'te', 'ka', 'th', 'el', 'latin', 
            'arabic', 'east_slavic', 'cyrillic', 'devanagari'
        ]
        
        lang_to_use = config.lang
        if lang_to_use and lang_to_use not in valid_languages:
            logger.warning(f"Invalid language code '{lang_to_use}', using None (auto-detect)")
            lang_to_use = None
        
        # Run MinerU command
        MineruParser._run_mineru_command(
            input_path=str(input_file),
            output_dir=str(output_dir),
            method=config.method,
            lang=lang_to_use,
            backend=config.backend,
            start_page=config.start_page,
            end_page=config.end_page,
            formula=config.formula,
            table=config.table,
            device=config.device,
            source=config.source,
            vlm_url=config.vlm_url,
        )
        
        processing_status[task_id]["progress"] = 90.0
        processing_status[task_id]["message"] = "Processing completed, finalizing..."
        
        # Verify output exists
        auto_dir = output_dir / "auto"
        if not auto_dir.exists():
            auto_dir = output_dir
        
        if not auto_dir.exists():
            raise Exception("MinerU output directory not found")
        
        processing_status[task_id]["status"] = "completed"
        processing_status[task_id]["progress"] = 100.0
        processing_status[task_id]["message"] = "Processing completed successfully"
        processing_status[task_id]["output_dir"] = str(output_dir)
        processing_status[task_id]["completed_at"] = datetime.now().isoformat()
        processing_status[task_id]["completed_at"] = datetime.now().isoformat()
        
    except Exception as e:
        logger.error(f"Error processing file {task_id}: {e}")
        traceback.print_exc()
        processing_status[task_id]["status"] = "failed"
        processing_status[task_id]["error"] = str(e)
        processing_status[task_id]["message"] = f"Processing failed: {str(e)}"


@app.post("/mineru/upload", response_model=ProcessingStatus)
async def upload_and_process(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    method: str = "auto",
    lang: Optional[str] = None,
    backend: Optional[str] = None,
    start_page: Optional[int] = None,
    end_page: Optional[int] = None,
    formula: bool = True,
    table: bool = True,
    device: Optional[str] = None,
    source: Optional[str] = None,
    vlm_url: Optional[str] = None,
):
    """
    Upload a file and process it with MinerU
    
    Configuration options:
    - method: Parsing method (auto, ocr, txt)
    - lang: Document language for OCR
    - backend: Parsing backend
    - start_page: Starting page (0-based)
    - end_page: Ending page (0-based)
    - formula: Enable formula parsing (default: True)
    - table: Enable table parsing (default: True)
    - device: Inference device (cpu, cuda, etc.)
    - source: Model source
    - vlm_url: VLM server URL (for vlm-sglang-client backend)
    """
    try:
        # Generate task ID
        task_id = f"mineru_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        # Create output directory
        output_dir = get_output_dir(task_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded file - handle large files efficiently
        input_file = output_dir / file.filename
        file_size = 0
        chunk_size = 1024 * 1024  # 1MB chunks
        
        logger.info(f"Receiving file: {file.filename} (chunked upload)")
        
        with open(input_file, "wb") as f:
            while True:
                chunk = await file.read(chunk_size)
                if not chunk:
                    break
                f.write(chunk)
                file_size += len(chunk)
                # Log progress for large files
                if file_size % (10 * 1024 * 1024) == 0:  # Every 10MB
                    logger.info(f"Uploaded {file_size / (1024 * 1024):.1f} MB")
        
        logger.info(f"File upload complete: {file.filename} ({file_size / (1024 * 1024):.1f} MB)")
        
        # Initialize status
        processing_status[task_id] = {
            "task_id": task_id,
            "status": "pending",
            "progress": 0.0,
            "message": "File uploaded, waiting to process...",
            "output_dir": None,
            "error": None,
            "created_at": datetime.now().isoformat(),
            "completed_at": None,
        }
        
        # Create config
        config = MinerUConfig(
            method=method,
            lang=lang,
            backend=backend,
            start_page=start_page,
            end_page=end_page,
            formula=formula,
            table=table,
            device=device,
            source=source,
            vlm_url=vlm_url,
        )
        
        # Start background processing
        background_tasks.add_task(
            process_file_with_mineru,
            task_id,
            input_file,
            output_dir,
            config
        )
        
        return ProcessingStatus(**processing_status[task_id])
        
    except Exception as e:
        logger.error(f"Error uploading file: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/mineru/status/{task_id}", response_model=ProcessingStatus)
async def get_status(task_id: str):
    """Get processing status for a task"""
    task_id = unquote(task_id)
    
    if task_id not in processing_status:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    return ProcessingStatus(**processing_status[task_id])


@app.get("/mineru/results/{task_id}")
async def get_results(task_id: str):
    """Get processing results for a task"""
    task_id = unquote(task_id)
    
    if task_id not in processing_status:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    status = processing_status[task_id]
    
    if status["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Task {task_id} is not completed. Current status: {status['status']}"
        )
    
    output_dir = Path(status["output_dir"])
    
    # MinerU creates nested structure: {task_id}/{filename}/auto/
    # Try to find auto directory - could be directly in output_dir or in a subdirectory
    auto_dir = None
    possible_auto_dirs = [
        output_dir / "auto",  # Direct auto directory
    ]
    
    # Also check subdirectories (MinerU creates {filename}/auto/ structure)
    for subdir in output_dir.iterdir():
        if subdir.is_dir():
            possible_auto_dirs.append(subdir / "auto")
            possible_auto_dirs.append(subdir)  # Sometimes files are directly in subdir
    
    # Find the first existing auto directory
    for possible_dir in possible_auto_dirs:
        if possible_dir.exists() and possible_dir.is_dir():
            auto_dir = possible_dir
            break
    
    # Fallback to output_dir if no auto directory found
    if not auto_dir:
        auto_dir = output_dir
    
    logger.info(f"Using output directory for results: {auto_dir}")
    
    # Find result files
    result_files = {
        "markdown": None,
        "json": None,
        "layout_pdf": None,
        "span_pdf": None,
        "origin_pdf": None,
        "images": [],
        "bounding_boxes": None,
    }
    
    # Find markdown file - try multiple patterns
    md_files = list(auto_dir.glob("*.md"))
    if not md_files:
        # Try in parent directory or recursively
        md_files = list(output_dir.rglob("*.md"))
    if md_files:
        result_files["markdown"] = str(md_files[0].relative_to(DEFAULT_OUTPUT_DIR))
    
    # Find JSON files
    json_files = list(auto_dir.glob("*_middle.json"))
    if not json_files:
        json_files = list(output_dir.rglob("*_middle.json"))
    if json_files:
        result_files["bounding_boxes"] = str(json_files[0].relative_to(DEFAULT_OUTPUT_DIR))
    
    # Find PDF files - try multiple naming patterns
    for pdf_file in auto_dir.glob("*_layout.pdf"):
        result_files["layout_pdf"] = str(pdf_file.relative_to(DEFAULT_OUTPUT_DIR))
        break
    if not result_files["layout_pdf"]:
        for pdf_file in output_dir.rglob("*_layout.pdf"):
            result_files["layout_pdf"] = str(pdf_file.relative_to(DEFAULT_OUTPUT_DIR))
            break
    
    for pdf_file in auto_dir.glob("*_span.pdf"):
        result_files["span_pdf"] = str(pdf_file.relative_to(DEFAULT_OUTPUT_DIR))
        break
    if not result_files["span_pdf"]:
        for pdf_file in output_dir.rglob("*_span.pdf"):
            result_files["span_pdf"] = str(pdf_file.relative_to(DEFAULT_OUTPUT_DIR))
            break
    
    for pdf_file in auto_dir.glob("*_origin.pdf"):
        result_files["origin_pdf"] = str(pdf_file.relative_to(DEFAULT_OUTPUT_DIR))
        break
    if not result_files["origin_pdf"]:
        for pdf_file in output_dir.rglob("*_origin.pdf"):
            result_files["origin_pdf"] = str(pdf_file.relative_to(DEFAULT_OUTPUT_DIR))
            break
    
    # Find images
    images_dir = auto_dir / "images"
    if images_dir.exists():
        result_files["images"] = [
            str(img.relative_to(DEFAULT_OUTPUT_DIR))
            for img in images_dir.glob("*.jpg")
        ] + [
            str(img.relative_to(DEFAULT_OUTPUT_DIR))
            for img in images_dir.glob("*.png")
        ]
    else:
        # Try to find images directory elsewhere
        for img_dir in output_dir.rglob("images"):
            if img_dir.is_dir():
                result_files["images"] = [
                    str(img.relative_to(DEFAULT_OUTPUT_DIR))
                    for img in img_dir.glob("*.jpg")
                ] + [
                    str(img.relative_to(DEFAULT_OUTPUT_DIR))
                    for img in img_dir.glob("*.png")
                ]
                break
    
    return {
        "task_id": task_id,
        "output_dir": str(output_dir.relative_to(DEFAULT_OUTPUT_DIR.parent)),
        "files": result_files,
    }


@app.get("/mineru/files/{file_path:path}")
async def serve_file(file_path: str):
    """Serve result files"""
    file_path = unquote(file_path)
    full_path = DEFAULT_OUTPUT_DIR / file_path
    
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    from fastapi.responses import FileResponse
    return FileResponse(full_path)


@app.get("/mineru/bounding_boxes/{task_id}")
async def get_bounding_boxes(task_id: str):
    """Get bounding boxes JSON for a task"""
    task_id = unquote(task_id)
    
    if task_id not in processing_status:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    status = processing_status[task_id]
    
    if status["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Task {task_id} is not completed. Current status: {status['status']}"
        )
    
    output_dir = Path(status["output_dir"])
    
    # MinerU creates nested structure: {task_id}/{filename}/auto/
    # Try to find auto directory - could be directly in output_dir or in a subdirectory
    auto_dir = None
    possible_auto_dirs = [
        output_dir / "auto",  # Direct auto directory
    ]
    
    # Also check subdirectories (MinerU creates {filename}/auto/ structure)
    for subdir in output_dir.iterdir():
        if subdir.is_dir():
            possible_auto_dirs.append(subdir / "auto")
            possible_auto_dirs.append(subdir)  # Sometimes files are directly in subdir
    
    # Find the first existing auto directory
    for possible_dir in possible_auto_dirs:
        if possible_dir.exists() and possible_dir.is_dir():
            auto_dir = possible_dir
            break
    
    # Fallback to output_dir if no auto directory found
    if not auto_dir:
        auto_dir = output_dir
    
    logger.info(f"Searching for bounding boxes in: {auto_dir}")
    
    # Find JSON file - try multiple patterns
    json_files = list(auto_dir.glob("*_middle.json"))
    if not json_files:
        # Try recursive search
        json_files = list(output_dir.rglob("*_middle.json"))
    
    if not json_files:
        # Also try content_list.json as fallback
        content_list_files = list(auto_dir.glob("*_content_list.json"))
        if not content_list_files:
            content_list_files = list(output_dir.rglob("*_content_list.json"))
        if content_list_files:
            logger.info(f"Using content_list.json as bounding boxes source")
            with open(content_list_files[0], "r", encoding="utf-8") as f:
                return json.load(f)
        raise HTTPException(status_code=404, detail="Bounding boxes JSON not found")
    
    try:
        with open(json_files[0], "r", encoding="utf-8") as f:
            content = f.read().strip()
            if content:
                return json.loads(content)
            else:
                # Empty file, try content_list.json
                content_list_files = list(output_dir.rglob("*_content_list.json"))
                if content_list_files:
                    with open(content_list_files[0], "r", encoding="utf-8") as f2:
                        return json.load(f2)
                raise HTTPException(status_code=404, detail="Bounding boxes JSON is empty")
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in {json_files[0]}: {e}")
        raise HTTPException(status_code=500, detail=f"Invalid JSON format: {str(e)}")


@app.get("/mineru/download/{task_id}")
async def download_results_zip(task_id: str):
    """
    Download all processing results as a ZIP file
    
    Includes:
    - Markdown file
    - Bounding boxes JSON
    - All PDF files (layout, span, origin)
    - All extracted images
    - Original input file
    """
    task_id = unquote(task_id)
    
    if task_id not in processing_status:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    status = processing_status[task_id]
    
    if status["status"] != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Task {task_id} is not completed. Current status: {status['status']}"
        )
    
    output_dir = Path(status["output_dir"])
    
    # Find auto directory (MinerU creates nested structure)
    auto_dir = None
    possible_auto_dirs = [output_dir / "auto"]
    for subdir in output_dir.iterdir():
        if subdir.is_dir():
            possible_auto_dirs.append(subdir / "auto")
            possible_auto_dirs.append(subdir)
    
    for possible_dir in possible_auto_dirs:
        if possible_dir.exists() and possible_dir.is_dir():
            auto_dir = possible_dir
            break
    
    if not auto_dir:
        auto_dir = output_dir
    
    # Create ZIP file in memory
    zip_buffer = io.BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        # Add markdown file
        md_files = list(auto_dir.glob("*.md"))
        if not md_files:
            md_files = list(output_dir.rglob("*.md"))
        if md_files:
            zip_file.write(md_files[0], f"extracted_text.md")
        
        # Add JSON files
        json_files = list(auto_dir.glob("*_middle.json"))
        if not json_files:
            json_files = list(output_dir.rglob("*_middle.json"))
        if json_files:
            zip_file.write(json_files[0], f"bounding_boxes.json")
        
        # Add content_list.json if exists
        content_list_files = list(auto_dir.glob("*_content_list.json"))
        if not content_list_files:
            content_list_files = list(output_dir.rglob("*_content_list.json"))
        if content_list_files:
            zip_file.write(content_list_files[0], f"content_list.json")
        
        # Add PDF files
        pdf_files = list(auto_dir.glob("*.pdf"))
        if not pdf_files:
            pdf_files = list(output_dir.rglob("*.pdf"))
        for pdf_file in pdf_files:
            zip_file.write(pdf_file, pdf_file.name)
        
        # Add images
        images_dir = auto_dir / "images"
        if images_dir.exists():
            for img_file in images_dir.glob("*"):
                if img_file.is_file():
                    zip_file.write(img_file, f"images/{img_file.name}")
        else:
            # Try to find images directory elsewhere
            for img_dir in output_dir.rglob("images"):
                if img_dir.is_dir():
                    for img_file in img_dir.glob("*"):
                        if img_file.is_file():
                            zip_file.write(img_file, f"images/{img_file.name}")
                    break
        
        # Add original input file if it exists
        input_files = list(output_dir.glob("*"))
        for input_file in input_files:
            if input_file.is_file() and input_file.suffix.lower() in ['.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp']:
                if input_file.parent == output_dir:  # Only add files directly in output_dir, not in subdirs
                    zip_file.write(input_file, f"original_{input_file.name}")
    
    zip_buffer.seek(0)
    
    return Response(
        content=zip_buffer.getvalue(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f"attachment; filename=mineru_results_{task_id}.zip"
        }
    )


@app.get("/mineru/detected_data/{task_id}")
async def get_detected_data(task_id: str):
    """
    Get detected data with bounding boxes for visualization
    
    Returns structured data with:
    - Text blocks with bounding boxes
    - Images with bounding boxes
    - Tables with bounding boxes
    - Formulas with bounding boxes
    """
    task_id = unquote(task_id)
    
    # Try to get output directory from processing_status, or search for it
    output_dir = None
    if task_id in processing_status:
        status = processing_status[task_id]
        if status.get("status") != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Task {task_id} is not completed. Current status: {status.get('status', 'unknown')}"
            )
        output_dir = Path(status.get("output_dir", ""))
    
    # If not in processing_status, try to find output directory
    if not output_dir or not output_dir.exists():
        potential_dir = DEFAULT_OUTPUT_DIR / task_id
        if potential_dir.exists():
            output_dir = potential_dir
        else:
            # Try to find any directory matching the task_id pattern
            if DEFAULT_OUTPUT_DIR.exists():
                matching_dirs = [d for d in DEFAULT_OUTPUT_DIR.iterdir() 
                               if d.is_dir() and task_id in d.name]
                if matching_dirs:
                    output_dir = matching_dirs[0]
    
    if not output_dir or not output_dir.exists():
        raise HTTPException(
            status_code=404, 
            detail=f"Task {task_id} not found. Output directory does not exist."
        )
    
    # MinerU creates nested structure: {task_id}/{filename}/auto/
    # Try to find auto directory - could be directly in output_dir or in a subdirectory
    auto_dir = None
    possible_auto_dirs = [
        output_dir / "auto",  # Direct auto directory
    ]
    
    # Also check subdirectories (MinerU creates {filename}/auto/ structure)
    for subdir in output_dir.iterdir():
        if subdir.is_dir():
            possible_auto_dirs.append(subdir / "auto")
            possible_auto_dirs.append(subdir)  # Sometimes files are directly in subdir
    
    # Find the first existing auto directory
    for possible_dir in possible_auto_dirs:
        if possible_dir.exists() and possible_dir.is_dir():
            auto_dir = possible_dir
            break
    
    # Fallback to output_dir if no auto directory found
    if not auto_dir:
        auto_dir = output_dir
    
    logger.info(f"Searching for content_list.json in: {auto_dir}")
    
    # Read content_list.json - this is the primary source of data
    # Try multiple search patterns
    content_list_files = list(auto_dir.glob("*_content_list.json"))
    if not content_list_files:
        # Try recursive search
        content_list_files = list(output_dir.rglob("*_content_list.json"))
    
    content_list = []
    if content_list_files:
        try:
            with open(content_list_files[0], "r", encoding="utf-8") as f:
                content_list = json.load(f)
            logger.info(f"Loaded content_list.json from {content_list_files[0]} with {len(content_list)} items")
        except Exception as e:
            logger.warning(f"Could not read content_list.json: {e}")
            import traceback
            traceback.print_exc()
    else:
        logger.warning(f"No content_list.json found in {auto_dir} or subdirectories")
        # List what files we do have
        all_files = list(auto_dir.glob("*"))
        logger.info(f"Available files in {auto_dir}: {[f.name for f in all_files[:10]]}")
    
    # Read middle.json for additional bounding box details (if available)
    json_files = list(auto_dir.glob("*_middle.json"))
    if not json_files:
        json_files = list(output_dir.rglob("*_middle.json"))
    
    middle_data = None
    if json_files:
        try:
            with open(json_files[0], "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content:  # Only parse if file is not empty
                    middle_data = json.loads(content)
                    logger.info(f"Loaded middle.json from {json_files[0]}")
        except json.JSONDecodeError:
            logger.warning(f"middle.json is not valid JSON (might be empty)")
        except Exception as e:
            logger.warning(f"Could not read middle.json: {e}")
    
    # Extract detected data
    detected_data = {
        "text_blocks": [],
        "images": [],
        "tables": [],
        "formulas": [],
        "pages": {}
    }
    
    # Process content_list.json - this is the main data source
    # According to MinerU docs: https://opendatalab.github.io/MinerU/reference/output_files/
    if isinstance(content_list, list) and len(content_list) > 0:
        logger.info(f"Processing {len(content_list)} items from content_list.json")
        
        # Group items by page
        pages_dict = {}
        
        for item in content_list:
            if not isinstance(item, dict):
                continue
                
            item_type = item.get("type", "").lower()
            page_idx = item.get("page_idx", item.get("page", 0))
            page_num = page_idx + 1 if isinstance(page_idx, int) and page_idx >= 0 else 1
            
            # Initialize page if not exists
            if page_num not in pages_dict:
                pages_dict[page_num] = {
                    "page_number": page_num,
                    "elements": []
                }
            
            # BBox format: [x0, y0, x1, y1] in normalized coordinates (0-1000 range)
            bbox = item.get("bbox", [])
            if not isinstance(bbox, list) or len(bbox) != 4:
                bbox = []
            
            element_data = {
                "type": item_type,
                "bbox": bbox,
                "page": page_num
            }
            
            # Process based on type according to MinerU documentation
            if item_type == "text":
                text = item.get("text", "").strip()
                if text:  # Only add non-empty text blocks
                    element_data["text"] = text
                    element_data["text_level"] = item.get("text_level", 0)
                    detected_data["text_blocks"].append(element_data)
                    pages_dict[page_num]["elements"].append(element_data)
            elif item_type == "image":
                img_path = item.get("img_path", item.get("image_path", ""))
                element_data["image_path"] = img_path
                element_data["caption"] = item.get("image_caption", [])
                element_data["footnote"] = item.get("image_footnote", [])
                detected_data["images"].append(element_data)
                pages_dict[page_num]["elements"].append(element_data)
            elif item_type == "table":
                table_body = item.get("table_body", "")
                element_data["table_body"] = table_body
                element_data["caption"] = item.get("table_caption", [])
                element_data["footnote"] = item.get("table_footnote", [])
                detected_data["tables"].append(element_data)
                pages_dict[page_num]["elements"].append(element_data)
            elif item_type in ["equation", "formula"]:
                latex = item.get("latex", "")
                text = item.get("text", "")
                element_data["formula"] = latex
                element_data["text"] = text
                detected_data["formulas"].append(element_data)
                pages_dict[page_num]["elements"].append(element_data)
            elif item_type == "code":
                # Code blocks can have code_body and optional code_caption
                code_body = item.get("code_body", "")
                element_data["code_body"] = code_body
                element_data["code_caption"] = item.get("code_caption", [])
                element_data["sub_type"] = item.get("sub_type", "code")
                detected_data["text_blocks"].append(element_data)  # Treat code as text for display
                pages_dict[page_num]["elements"].append(element_data)
            elif item_type == "list":
                # List items
                list_items = item.get("list_items", [])
                element_data["list_items"] = list_items
                element_data["sub_type"] = item.get("sub_type", "text")
                # Convert list to text for display
                element_data["text"] = "\n".join([f"- {item}" for item in list_items])
                detected_data["text_blocks"].append(element_data)
                pages_dict[page_num]["elements"].append(element_data)
            else:
                # Other types (header, footer, page_number, etc.) or unknown
                text = item.get("text", item.get("content", ""))
                if text:
                    element_data["text"] = text
                    element_data["content"] = str(item)
                    detected_data["text_blocks"].append(element_data)
                    pages_dict[page_num]["elements"].append(element_data)
        
        # Store pages
        detected_data["pages"] = pages_dict
        
        logger.info(f"Extracted: {len(detected_data['text_blocks'])} text blocks, "
                   f"{len(detected_data['images'])} images, "
                   f"{len(detected_data['tables'])} tables, "
                   f"{len(detected_data['formulas'])} formulas")
        
        # If we got nothing, log a warning
        if (len(detected_data['text_blocks']) == 0 and 
            len(detected_data['images']) == 0 and 
            len(detected_data['tables']) == 0 and 
            len(detected_data['formulas']) == 0):
            logger.warning(f"No data extracted from {len(content_list)} items. Sample item: {content_list[0] if content_list else 'N/A'}")
    
    # Also try to process middle.json if available and content_list was empty
    elif middle_data and isinstance(middle_data, dict):
        logger.info("Processing middle.json as fallback")
        pages = middle_data.get("pages", [])
        if not pages and isinstance(middle_data.get("data"), list):
            pages = middle_data.get("data", [])
        
        for page_idx, page_data in enumerate(pages):
            if not isinstance(page_data, dict):
                continue
                
            page_info = {
                "page_number": page_idx + 1,
                "width": page_data.get("width", page_data.get("page_width", 0)),
                "height": page_data.get("height", page_data.get("page_height", 0)),
                "elements": []
            }
            
            elements = page_data.get("elements", page_data.get("blocks", page_data.get("content", [])))
            if not isinstance(elements, list):
                elements = []
                
            for element in elements:
                if not isinstance(element, dict):
                    continue
                    
                element_type = element.get("type", element.get("block_type", "unknown"))
                bbox = element.get("bbox", element.get("bounding_box", element.get("box", [])))
                text = element.get("text", element.get("content", ""))
                
                element_data = {
                    "type": element_type,
                    "bbox": bbox if isinstance(bbox, list) else [],
                    "text": text,
                    "page": page_idx + 1
                }
                
                if element_type == "text" or element_type == "paragraph":
                    if text.strip():
                        detected_data["text_blocks"].append(element_data)
                elif element_type == "image" or element_type == "figure":
                    element_data["image_path"] = element.get("image_path", element.get("img_path", ""))
                    detected_data["images"].append(element_data)
                elif element_type == "table":
                    element_data["table_data"] = element.get("table_data", element.get("table", []))
                    detected_data["tables"].append(element_data)
                elif element_type == "formula" or element_type == "equation":
                    element_data["formula"] = element.get("formula", element.get("equation", text))
                    detected_data["formulas"].append(element_data)
                
                page_info["elements"].append(element_data)
            
            detected_data["pages"][page_idx + 1] = page_info
    
    return {
        "task_id": task_id,
        "detected_data": detected_data,
        "summary": {
            "total_text_blocks": len(detected_data["text_blocks"]),
            "total_images": len(detected_data["images"]),
            "total_tables": len(detected_data["tables"]),
            "total_formulas": len(detected_data["formulas"]),
            "total_pages": len(detected_data["pages"])
        }
    }


@app.get("/")
async def root():
    """Root endpoint - API information"""
    return {
        "service": "MinerU API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "upload": "POST /mineru/upload",
            "status": "GET /mineru/status/{task_id}",
            "results": "GET /mineru/results/{task_id}",
            "detected_data": "GET /mineru/detected_data/{task_id}",
            "bounding_boxes": "GET /mineru/bounding_boxes/{task_id}",
            "download": "GET /mineru/download/{task_id}",
            "files": "GET /mineru/files/{file_path}",
            "health": "GET /health",
            "docs": "GET /docs",
            "openapi": "GET /openapi.json"
        },
        "description": "Standalone MinerU document processing API - separate from LightRAG",
        "ui": "Use Streamlit UI: streamlit run mineru_streamlit.py"
    }


@app.get("/mineru/tasks")
async def list_all_tasks():
    """
    List all processed tasks
    
    Returns a list of all tasks with their status and metadata
    """
    tasks = []
    
    # Get tasks from processing_status
    for task_id, status in processing_status.items():
        tasks.append({
            "task_id": task_id,
            "status": status.get("status", "unknown"),
            "progress": status.get("progress", 0.0),
            "message": status.get("message", ""),
            "output_dir": status.get("output_dir"),
            "created_at": status.get("created_at", ""),
            "completed_at": status.get("completed_at", "")
        })
    
    # Also scan output directory for tasks not in processing_status
    if DEFAULT_OUTPUT_DIR.exists():
        for task_dir in DEFAULT_OUTPUT_DIR.iterdir():
            if task_dir.is_dir():
                task_id = task_dir.name
                if task_id not in processing_status:
                    # Try to determine status from directory
                    auto_dir = task_dir / "auto"
                    if not auto_dir.exists():
                        auto_dir = task_dir
                    
                    # Check if processing is complete
                    has_output = any(auto_dir.glob("*.json")) or any(auto_dir.glob("*.md"))
                    
                    tasks.append({
                        "task_id": task_id,
                        "status": "completed" if has_output else "unknown",
                        "progress": 100.0 if has_output else 0.0,
                        "message": "Found in output directory",
                        "output_dir": str(task_dir),
                        "created_at": "",
                        "completed_at": ""
                    })
    
    # Sort by task_id (which includes timestamp) descending
    tasks.sort(key=lambda x: x["task_id"], reverse=True)
    
    return {
        "total": len(tasks),
        "tasks": tasks
    }


@app.delete("/mineru/tasks/{task_id}")
async def delete_task(task_id: str):
    """
    Delete a task and its output directory
    
    Removes the task from processing_status and deletes the output directory
    """
    task_id = unquote(task_id)
    
    # Remove from processing_status
    if task_id in processing_status:
        del processing_status[task_id]
    
    # Delete output directory
    output_dir = DEFAULT_OUTPUT_DIR / task_id
    deleted = False
    
    if output_dir.exists() and output_dir.is_dir():
        import shutil
        try:
            shutil.rmtree(output_dir)
            deleted = True
            logger.info(f"Deleted output directory for task {task_id}")
        except Exception as e:
            logger.error(f"Error deleting output directory for task {task_id}: {e}")
            raise HTTPException(status_code=500, detail=f"Failed to delete output directory: {str(e)}")
    
    if not deleted and task_id not in processing_status:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    
    return {
        "task_id": task_id,
        "deleted": True,
        "message": "Task and output directory deleted successfully"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "ok", "service": "mineru-api"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9622)

