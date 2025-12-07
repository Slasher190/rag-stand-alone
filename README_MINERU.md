# MinerU Standalone API & Streamlit UI

This is a standalone MinerU processing system, completely separate from LightRAG. It provides:

1. **MinerU API Server** - FastAPI-based REST API for document processing
2. **Streamlit UI** - Interactive web interface for uploading and analyzing documents

## Features

- ✅ **Separate from LightRAG** - Independent API and UI
- ✅ **Real-time Processing** - Live status updates and progress tracking
- ✅ **Configurable Options** - Full MinerU configuration support
- ✅ **Bounding Box Visualization** - View extracted bounding boxes
- ✅ **Multiple Output Formats** - Markdown, JSON, PDFs, Images

## Quick Start

### 1. Start the MinerU API Server

```bash
python run_mineru_api.py
```

The API will be available at `http://localhost:9622`

### 2. Start the Streamlit UI

```bash
streamlit run mineru_streamlit.py
```

The UI will open in your browser at `http://localhost:8501`

## API Endpoints

### Upload & Process
```
POST /mineru/upload
```

**Parameters:**
- `file`: File to upload (multipart/form-data)
- `method`: Parsing method (`auto`, `ocr`, `txt`)
- `lang`: Document language (optional)
- `backend`: Parsing backend (optional)
- `start_page`: Starting page (0-based, optional)
- `end_page`: Ending page (0-based, optional)
- `formula`: Enable formula parsing (default: `true`)
- `table`: Enable table parsing (default: `true`)
- `device`: Inference device (`cpu`, `cuda`, optional)
- `source`: Model source (optional)
- `vlm_url`: VLM server URL (optional)

**Response:**
```json
{
  "task_id": "mineru_20251201_120000_abc123",
  "status": "pending",
  "progress": 0.0,
  "message": "File uploaded, waiting to process...",
  "output_dir": null,
  "error": null
}
```

### Get Status
```
GET /mineru/status/{task_id}
```

**Response:**
```json
{
  "task_id": "mineru_20251201_120000_abc123",
  "status": "processing",
  "progress": 45.0,
  "message": "Processing page 5 of 10...",
  "output_dir": null,
  "error": null
}
```

### Get Results
```
GET /mineru/results/{task_id}
```

**Response:**
```json
{
  "task_id": "mineru_20251201_120000_abc123",
  "output_dir": "mineru_output/mineru_20251201_120000_abc123",
  "files": {
    "markdown": "mineru_20251201_120000_abc123/auto/file.md",
    "json": "mineru_20251201_120000_abc123/auto/file_middle.json",
    "layout_pdf": "mineru_20251201_120000_abc123/auto/file_layout.pdf",
    "span_pdf": "mineru_20251201_120000_abc123/auto/file_span.pdf",
    "origin_pdf": "mineru_20251201_120000_abc123/auto/file_origin.pdf",
    "images": ["mineru_20251201_120000_abc123/auto/images/img1.jpg"]
  }
}
```

### Get Bounding Boxes
```
GET /mineru/bounding_boxes/{task_id}
```

Returns the bounding boxes JSON data.

### Get Detected Data
```
GET /mineru/detected_data/{task_id}
```

Returns structured detected data with bounding boxes for visualization:
- Text blocks with bounding boxes
- Images with bounding boxes and captions
- Tables with bounding boxes
- Formulas with bounding boxes
- Page-by-page breakdown

**Response:**
```json
{
  "task_id": "mineru_20251201_120000_abc123",
  "detected_data": {
    "text_blocks": [
      {
        "type": "text",
        "text": "Document content...",
        "bbox": [x0, y0, x1, y1],
        "page": 1
      }
    ],
    "images": [...],
    "tables": [...],
    "formulas": [...],
    "pages": {
      "1": {
        "page_number": 1,
        "width": 595,
        "height": 842,
        "elements": [...]
      }
    }
  },
  "summary": {
    "total_text_blocks": 50,
    "total_images": 5,
    "total_tables": 2,
    "total_formulas": 3,
    "total_pages": 10
  }
}
```

### Download Results as ZIP
```
GET /mineru/download/{task_id}
```

Downloads all processing results as a ZIP file. Perfect for frontend integration!

**ZIP Contents:**
- `extracted_text.md` - Extracted markdown text
- `bounding_boxes.json` - Detailed bounding boxes JSON
- `content_list.json` - Structured content list
- `*_layout.pdf` - PDF with highlighted bounding boxes
- `*_span.pdf` - PDF with text spans
- `*_origin.pdf` - Original processed PDF
- `images/` - Directory with all extracted images
- `original_*` - Original input file

### Serve Files
```
GET /mineru/files/{file_path}
```

Serves result files (PDFs, images, markdown, JSON).

## Configuration Options

### Parsing Method
- **`auto`**: Automatic detection (default)
- **`ocr`**: OCR-focused parsing
- **`txt`**: Text extraction only

### Device
- **`cpu`**: CPU processing
- **`cuda`**: GPU acceleration (if available)

### Advanced Options
- **Language**: Document language for OCR optimization (e.g., `en`, `zh`, `ja`)
- **Backend**: Parsing backend (`pipeline`, `vlm-sglang-client`)
- **Page Range**: Process specific pages (`start_page`, `end_page`)
- **Formula Parsing**: Enable/disable formula extraction
- **Table Parsing**: Enable/disable table extraction

## Streamlit UI Features

1. **File Upload**: Drag and drop or browse to upload documents
2. **Configuration Panel**: Adjust MinerU settings in the sidebar
3. **Real-time Status**: Live progress updates during processing
4. **Visualization with Highlighted Sections**: 
   - View Layout PDF with highlighted bounding boxes
   - See detected text blocks, images, tables, and formulas
   - Interactive display of detected data with bounding box coordinates
5. **Detected Data Display**: 
   - Summary metrics (text blocks, images, tables, formulas)
   - Page-by-page breakdown of detected elements
   - Bounding box coordinates for each element
6. **ZIP Download**: Download all results as a single ZIP file
7. **Results Display**: View extracted content, bounding boxes, PDFs, and images
8. **Auto-refresh**: Automatically updates status while processing

## Output Structure

```
mineru_output/
└── mineru_20251201_120000_abc123/
    └── auto/
        ├── file.md                    # Extracted markdown
        ├── file_middle.json           # Bounding boxes
        ├── file_layout.pdf            # Layout PDF
        ├── file_span.pdf              # Span PDF
        ├── file_origin.pdf            # Original PDF
        └── images/
            └── img1.jpg               # Extracted images
```

## Example Usage

### Using cURL

```bash
# Upload a file
curl -X POST "http://localhost:9622/mineru/upload" \
  -F "file=@document.pdf" \
  -F "method=auto" \
  -F "formula=true" \
  -F "table=true"

# Check status
curl "http://localhost:9622/mineru/status/mineru_20251201_120000_abc123"

# Get results
curl "http://localhost:9622/mineru/results/mineru_20251201_120000_abc123"
```

### Using Python

```python
import requests

# Upload file
with open("document.pdf", "rb") as f:
    response = requests.post(
        "http://localhost:9622/mineru/upload",
        files={"file": f},
        params={"method": "auto", "formula": True, "table": True}
    )
    task_id = response.json()["task_id"]

# Check status
status = requests.get(f"http://localhost:9622/mineru/status/{task_id}").json()
print(f"Status: {status['status']}, Progress: {status['progress']}%")

# Get results when completed
if status["status"] == "completed":
    results = requests.get(f"http://localhost:9622/mineru/results/{task_id}").json()
    print(f"Output directory: {results['output_dir']}")
```

## Frontend Integration

The API is designed for easy frontend integration:

1. **Upload File**: POST to `/mineru/upload` with file and configuration
2. **Poll Status**: GET `/mineru/status/{task_id}` to check progress
3. **Get Results**: GET `/mineru/results/{task_id}` when status is "completed"
4. **Get Detected Data**: GET `/mineru/detected_data/{task_id}` for visualization data
5. **Download ZIP**: GET `/mineru/download/{task_id}` to get all files at once
6. **Display Files**: GET `/mineru/files/{file_path}` to serve individual files

### Example Frontend Flow

```javascript
// 1. Upload
const formData = new FormData();
formData.append('file', fileInput.files[0]);
const uploadResponse = await fetch('http://localhost:9622/mineru/upload?method=auto', {
  method: 'POST',
  body: formData
});
const { task_id } = await uploadResponse.json();

// 2. Poll status
const checkStatus = async () => {
  const statusResponse = await fetch(`http://localhost:9622/mineru/status/${task_id}`);
  const status = await statusResponse.json();
  
  if (status.status === 'completed') {
    // 3. Get detected data for visualization
    const detectedResponse = await fetch(`http://localhost:9622/mineru/detected_data/${task_id}`);
    const detectedData = await detectedResponse.json();
    
    // 4. Download ZIP
    const zipResponse = await fetch(`http://localhost:9622/mineru/download/${task_id}`);
    const zipBlob = await zipResponse.blob();
    // Save or process ZIP file
  } else if (status.status === 'processing') {
    setTimeout(checkStatus, 2000); // Poll again
  }
};
checkStatus();
```

## Notes

- The MinerU API runs on port **9622** (separate from the main RAG-Anything API on 9621)
- All processing is done asynchronously in the background
- Output files are stored in `./mineru_output/` directory
- The API is completely independent of LightRAG and can be used standalone
- The Layout PDF already contains highlighted bounding boxes - perfect for visualization
- ZIP download includes all files for easy frontend integration

