#!/usr/bin/env python
"""
Streamlit UI for MinerU Document Processing
Standalone UI for MinerU extraction with real-time analysis
"""

import streamlit as st
import requests
import json
import time
from pathlib import Path
from typing import Optional, Dict, Any
import base64
from io import BytesIO

# Page configuration
st.set_page_config(
    page_title="MinerU Document Processor",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API endpoint (configurable)
API_BASE_URL = st.sidebar.text_input(
    "API Base URL",
    value="http://localhost:9622",
    help="Base URL for MinerU API server"
)

# Custom CSS for better UI
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 1rem;
    }
    .status-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .status-processing {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .status-completed {
        background-color: #e8f5e9;
        border-left: 4px solid #4caf50;
    }
    .status-failed {
        background-color: #ffebee;
        border-left: 4px solid #f44336;
    }
    .config-section {
        background-color: #f5f5f5;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .bbox-highlight {
        position: absolute;
        border: 2px solid #ff0000;
        background-color: rgba(255, 0, 0, 0.1);
        pointer-events: none;
    }
</style>
""", unsafe_allow_html=True)


def check_api_health() -> bool:
    """Check if API is available"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        return response.status_code == 200
    except:
        return False


def upload_file(
    file,
    method: str,
    lang: Optional[str],
    backend: Optional[str],
    start_page: Optional[int],
    end_page: Optional[int],
    formula: bool,
    table: bool,
    device: Optional[str],
    source: Optional[str],
    vlm_url: Optional[str],
) -> Optional[str]:
    """Upload file to API"""
    try:
        files = {"file": (file.name, file.getvalue(), file.type)}
        params = {
            "method": method,
            "formula": formula,
            "table": table,
        }
        
        if lang:
            params["lang"] = lang
        if backend:
            params["backend"] = backend
        if start_page is not None:
            params["start_page"] = start_page
        if end_page is not None:
            params["end_page"] = end_page
        if device:
            params["device"] = device
        if source:
            params["source"] = source
        if vlm_url:
            params["vlm_url"] = vlm_url
        
        # For large files, use a longer timeout
        # Calculate timeout based on file size: 1 minute per 10MB + 2 minutes base
        file_size_mb = uploaded_file.size / (1024 * 1024)
        timeout_seconds = max(300, int(file_size_mb * 6) + 120)  # At least 5 minutes, +6 seconds per MB
        
        response = requests.post(
            f"{API_BASE_URL}/mineru/upload",
            files=files,
            params=params,
            timeout=timeout_seconds
        )
        response.raise_for_status()
        return response.json()["task_id"]
    except Exception as e:
        st.error(f"Upload failed: {str(e)}")
        return None


def get_status(task_id: str) -> Optional[Dict[str, Any]]:
    """Get processing status"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/mineru/status/{task_id}",
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Failed to get status: {str(e)}")
        return None


def get_results(task_id: str) -> Optional[Dict[str, Any]]:
    """Get processing results"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/mineru/results/{task_id}",
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Failed to get results: {str(e)}")
        return None


def get_bounding_boxes(task_id: str) -> Optional[Dict[str, Any]]:
    """Get bounding boxes data"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/mineru/bounding_boxes/{task_id}",
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Failed to get bounding boxes: {str(e)}")
        return None


def get_detected_data(task_id: str) -> Optional[Dict[str, Any]]:
    """Get detected data with bounding boxes"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/mineru/detected_data/{task_id}",
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Failed to get detected data: {str(e)}")
        return None


def download_zip(task_id: str) -> Optional[bytes]:
    """Download ZIP file with all results"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/mineru/download/{task_id}",
            timeout=30
        )
        response.raise_for_status()
        return response.content
    except Exception as e:
        st.error(f"Failed to download ZIP: {str(e)}")
        return None


def list_all_tasks() -> Optional[Dict[str, Any]]:
    """Get list of all processed tasks"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/mineru/tasks",
            timeout=5
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        st.error(f"Failed to get task list: {str(e)}")
        return None


def delete_task(task_id: str) -> bool:
    """Delete a task and its output"""
    try:
        response = requests.delete(
            f"{API_BASE_URL}/mineru/tasks/{task_id}",
            timeout=10
        )
        response.raise_for_status()
        return True
    except Exception as e:
        st.error(f"Failed to delete task: {str(e)}")
        return False


def display_file(file_path: str, file_type: str):
    """Display file content"""
    try:
        response = requests.get(
            f"{API_BASE_URL}/mineru/files/{file_path}",
            timeout=10
        )
        response.raise_for_status()
        
        if file_type == "pdf":
            # Display PDF
            base64_pdf = base64.b64encode(response.content).decode('utf-8')
            pdf_display = f'<iframe src="data:application/pdf;base64,{base64_pdf}" width="100%" height="600px"></iframe>'
            st.markdown(pdf_display, unsafe_allow_html=True)
        elif file_type == "markdown":
            # Display markdown
            st.markdown(response.text)
        elif file_type == "json":
            # Display JSON
            st.json(json.loads(response.text))
        elif file_type == "image":
            # Display image
            st.image(response.content)
    except Exception as e:
        st.error(f"Failed to display file: {str(e)}")


# Main UI
st.markdown('<div class="main-header">📄 MinerU Document Processor</div>', unsafe_allow_html=True)

# Check API health
if not check_api_health():
    st.error(f"⚠️ Cannot connect to API at {API_BASE_URL}. Please make sure the MinerU API server is running.")
    st.stop()

# Sidebar - Configuration
st.sidebar.header("⚙️ Configuration")

# Basic settings
method = st.sidebar.selectbox(
    "Parsing Method",
    ["auto", "ocr", "txt"],
    index=0,
    help="auto: Automatic detection, ocr: OCR-focused, txt: Text extraction"
)

device = st.sidebar.selectbox(
    "Device",
    [None, "cpu", "cuda"],
    index=0,
    format_func=lambda x: x or "Auto",
    help="Inference device"
)

# Advanced settings
with st.sidebar.expander("🔧 Advanced Options"):
    # Language selection dropdown - only MinerU supported languages
    lang_options = {
        "Auto (Detect)": None,
        "English": "en",
        "Chinese (Simplified)": "ch",
        "Chinese (Server)": "ch_server",
        "Chinese (Lite)": "ch_lite",
        "Chinese (Traditional)": "chinese_cht",
        "Japanese": "japan",
        "Korean": "korean",
        "Arabic": "arabic",
        "Thai": "th",
        "Tamil": "ta",
        "Telugu": "te",
        "Kannada": "ka",
        "Greek": "el",
        "Latin": "latin",
        "East Slavic": "east_slavic",
        "Cyrillic": "cyrillic",
        "Devanagari": "devanagari"
    }
    lang_display = st.selectbox(
        "Language",
        options=list(lang_options.keys()),
        index=0,
        help="Document language for OCR optimization (MinerU supported languages only)"
    )
    lang = lang_options[lang_display]
    
    # Backend selection
    backend = st.selectbox(
        "Backend",
        [None, "pipeline", "vlm-sglang-client"],
        index=0,
        format_func=lambda x: x or "Default",
        help="Parsing backend"
    )
    
    # Model source (only show if backend is selected)
    source = None
    if backend:
        source_options = {
            "Default": None,
            "HuggingFace": "huggingface",
            "ModelScope": "modelscope",
            "Local": "local"
        }
        source_display = st.selectbox(
            "Model Source",
            options=list(source_options.keys()),
            index=0,
            help="Model source for backend"
        )
        source = source_options[source_display]
    
    # VLM URL (only show if backend is vlm-sglang-client)
    vlm_url = None
    if backend == "vlm-sglang-client":
        vlm_url = st.text_input(
            "VLM Server URL",
            value="",
            help="VLM server URL (required for vlm-sglang-client backend)"
        )
        vlm_url = vlm_url if vlm_url else None
    
    # Page range
    use_page_range = st.checkbox("Specify Page Range", value=False, help="Process specific pages only")
    start_page = None
    end_page = None
    if use_page_range:
        col1, col2 = st.columns(2)
        with col1:
            start_page = st.number_input(
                "Start Page",
                min_value=0,
                value=0,
                help="Starting page (0-based, first page is 0)"
            )
        with col2:
            end_page = st.number_input(
                "End Page",
                min_value=0,
                value=0,
                help="Ending page (0-based, 0 = all remaining pages)"
            )
        if end_page == 0:
            end_page = None
    
    # Processing options
    st.markdown("**Processing Options:**")
    formula = st.checkbox("Enable Formula Parsing", value=True, help="Extract and parse mathematical formulas")
    table = st.checkbox("Enable Table Parsing", value=True, help="Extract and parse tables")

# Main content area
tab1, tab2, tab3 = st.tabs(["📤 Upload & Process", "📊 Results", "📋 All Documents"])

# Show notification if task_id is set from another tab
if "current_task_id" in st.session_state and st.session_state.current_task_id:
    if "show_view_notification" not in st.session_state:
        st.session_state.show_view_notification = True

with tab1:
    st.header("Upload Document")
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["pdf", "png", "jpg", "jpeg", "tiff", "bmp"],
        help="Supported formats: PDF, PNG, JPG, JPEG, TIFF, BMP"
    )
    
    if uploaded_file is not None:
        st.info(f"📄 File: {uploaded_file.name} ({uploaded_file.size / 1024:.2f} KB)")
        
        if st.button("🚀 Process Document", type="primary", key="process_doc_btn"):
            file_size_mb = uploaded_file.size / (1024 * 1024)
            if file_size_mb > 10:
                st.info(f"📤 Uploading large file ({file_size_mb:.1f} MB). This may take several minutes...")
            
            with st.spinner(f"Uploading file ({file_size_mb:.1f} MB)..."):
                try:
                    task_id = upload_file(
                        uploaded_file,
                        method,
                        lang,
                        backend,
                        start_page,
                        end_page,
                        formula,
                        table,
                        device,
                        source,
                        vlm_url,
                    )
                    
                    if task_id:
                        st.success(f"✅ File uploaded! Task ID: `{task_id}`")
                        st.session_state.current_task_id = task_id
                        st.session_state.task_started = True
                        
                        # Auto-redirect to results tab
                        st.rerun()
                    else:
                        st.error("❌ Upload failed. Please try again.")
                except requests.exceptions.Timeout:
                    st.error(f"⏱️ Upload timeout. File is too large ({file_size_mb:.1f} MB). The server may need more time. Please try again or use a smaller file.")
                except Exception as e:
                    st.error(f"❌ Upload failed: {str(e)}")

with tab2:
    st.header("Processing Status & Results")
    
    # Get task ID from session or input
    if "current_task_id" in st.session_state:
        task_id = st.session_state.current_task_id
    else:
        # Show quick access to recent tasks
        tasks_data = list_all_tasks()
        if tasks_data and tasks_data.get("tasks"):
            recent_tasks = [t["task_id"] for t in tasks_data.get("tasks", [])[:10]]
            task_id = st.selectbox(
                "Select Task ID",
                ["-- Select or Enter --"] + recent_tasks,
                help="Select from recent tasks or enter manually"
            )
            if task_id == "-- Select or Enter --":
                task_id = st.text_input("Or Enter Task ID", help="Enter the task ID from upload")
        else:
            task_id = st.text_input("Enter Task ID", help="Enter the task ID from upload")
    
    if task_id:
        # Status monitoring
        status_placeholder = st.empty()
        progress_placeholder = st.empty()
        
        # Poll for status
        if "task_started" in st.session_state or st.button("🔄 Refresh Status", key="refresh_status_btn"):
            status = get_status(task_id)
            
            if status:
                # Display status
                status_class = f"status-{status['status']}"
                status_icon = {
                    "pending": "⏳",
                    "processing": "⚙️",
                    "completed": "✅",
                    "failed": "❌"
                }.get(status["status"], "❓")
                
                status_placeholder.markdown(
                    f"""
                    <div class="status-box {status_class}">
                        <h3>{status_icon} Status: {status['status'].upper()}</h3>
                        <p>{status['message']}</p>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                
                # Progress bar
                progress_placeholder.progress(status["progress"] / 100.0)
                st.caption(f"Progress: {status['progress']:.1f}%")
                
                # Auto-refresh if processing
                if status["status"] == "processing":
                    time.sleep(2)
                    st.rerun()
                
                # Show results if completed
                if status["status"] == "completed":
                    st.success("🎉 Processing completed!")
                    
                    # Download ZIP button
                    col1, col2 = st.columns([3, 1])
                    with col2:
                        zip_data = download_zip(task_id)
                        if zip_data:
                            st.download_button(
                                label="📦 Download All Results (ZIP)",
                                data=zip_data,
                                file_name=f"mineru_results_{task_id}.zip",
                                mime="application/zip",
                                type="primary"
                            )
                    
                    results = get_results(task_id)
                    if results:
                        files = results.get("files", {})
                        
                        # Get detected data for visualization
                        detected_data = None
                        try:
                            detected_data = get_detected_data(task_id)
                        except Exception as e:
                            st.warning(f"Could not load detected data: {str(e)}")
                            detected_data = None
                        
                        # Visualization Section
                        st.subheader("🔍 Document Visualization with Detected Data")
                        
                        # Show summary
                        if detected_data and detected_data.get("summary"):
                            summary = detected_data.get("summary", {})
                            col1, col2, col3, col4 = st.columns(4)
                            with col1:
                                st.metric("Text Blocks", summary.get("total_text_blocks", 0))
                            with col2:
                                st.metric("Images", summary.get("total_images", 0))
                            with col3:
                                st.metric("Tables", summary.get("total_tables", 0))
                            with col4:
                                st.metric("Formulas", summary.get("total_formulas", 0))
                        else:
                            st.info("📊 Detected data will be shown here after processing completes")
                        
                        # PDF Viewer with Highlighted Sections
                        if files.get("layout_pdf") or files.get("span_pdf") or files.get("origin_pdf"):
                            pdf_tabs = []
                            if files.get("layout_pdf"):
                                pdf_tabs.append("Layout PDF (Highlighted)")
                            if files.get("span_pdf"):
                                pdf_tabs.append("Span PDF")
                            if files.get("origin_pdf"):
                                pdf_tabs.append("Original PDF")
                            
                            if pdf_tabs:
                                pdf_tabs_widget = st.tabs(pdf_tabs)
                                tab_idx = 0
                                
                                # Layout PDF - already has bounding boxes rendered
                                if files.get("layout_pdf"):
                                    with pdf_tabs_widget[tab_idx]:
                                        st.markdown("### 📄 Layout PDF with Highlighted Sections")
                                        st.info("💡 The Layout PDF shows highlighted bounding boxes for all detected elements (text, images, tables, formulas)")
                                        display_file(files["layout_pdf"], "pdf")
                                    tab_idx += 1
                                
                                # Span PDF
                                if files.get("span_pdf"):
                                    with pdf_tabs_widget[tab_idx]:
                                        st.markdown("### 📄 Span PDF with Text Spans")
                                        display_file(files["span_pdf"], "pdf")
                                    tab_idx += 1
                                
                                # Original PDF
                                if files.get("origin_pdf"):
                                    with pdf_tabs_widget[tab_idx]:
                                        st.markdown("### 📄 Original PDF")
                                        display_file(files["origin_pdf"], "pdf")
                                
                                # Show detected elements in a separate section
                                if detected_data and detected_data.get("detected_data"):
                                    st.subheader("📋 Detected Elements")
                                    detected = detected_data.get("detected_data", {})
                                    
                                    # Text blocks
                                    if detected.get("text_blocks"):
                                        with st.expander(f"📝 Text Blocks ({len(detected['text_blocks'])} found)", expanded=True):
                                            for idx, block in enumerate(detected["text_blocks"][:50]):  # Show first 50
                                                col1, col2 = st.columns([3, 1])
                                                with col1:
                                                    text_preview = block.get("text", "").strip()
                                                    if text_preview:
                                                        st.markdown(f"**Block {idx + 1}** (Page {block.get('page', '?')})")
                                                        if len(text_preview) > 300:
                                                            st.text_area(f"Text {idx + 1}", text_preview[:300] + "...", height=100, key=f"text_{idx}", label_visibility="collapsed")
                                                        else:
                                                            st.text_area(f"Text {idx + 1}", text_preview, height=min(100, len(text_preview) // 3), key=f"text_{idx}", label_visibility="collapsed")
                                                with col2:
                                                    if block.get("bbox"):
                                                        st.caption(f"📍 BBox:\n{block['bbox']}")
                                    
                                    # Images
                                    if detected.get("images"):
                                        with st.expander(f"🖼️ Images ({len(detected['images'])} found)", expanded=False):
                                            for idx, img in enumerate(detected["images"][:20]):  # Show first 20
                                                st.markdown(f"**Image {idx + 1}** (Page {img.get('page', '?')})")
                                                if img.get("caption"):
                                                    st.caption(f"Caption: {', '.join(img['caption']) if isinstance(img['caption'], list) else img['caption']}")
                                                if img.get("image_path"):
                                                    st.caption(f"Path: {img['image_path']}")
                                                if img.get("bbox"):
                                                    st.caption(f"📍 Bounding Box: {img['bbox']}")
                                    
                                    # Tables
                                    if detected.get("tables"):
                                        with st.expander(f"📊 Tables ({len(detected['tables'])} found)", expanded=False):
                                            for idx, table in enumerate(detected["tables"][:10]):  # Show first 10
                                                st.markdown(f"**Table {idx + 1}** (Page {table.get('page', '?')})")
                                                if table.get("table_body"):
                                                    st.code(table["table_body"][:1000] if len(str(table["table_body"])) > 1000 else table["table_body"])
                                                elif table.get("table_data"):
                                                    try:
                                                        st.dataframe(table["table_data"], use_container_width=True)
                                                    except:
                                                        st.code(str(table["table_data"])[:500])
                                                if table.get("caption"):
                                                    st.caption(f"Caption: {', '.join(table['caption']) if isinstance(table['caption'], list) else table['caption']}")
                                                if table.get("bbox"):
                                                    st.caption(f"📍 Bounding Box: {table['bbox']}")
                                    
                                    # Formulas
                                    if detected.get("formulas"):
                                        with st.expander(f"🧮 Formulas ({len(detected['formulas'])} found)", expanded=False):
                                            for idx, formula in enumerate(detected["formulas"][:20]):  # Show first 20
                                                st.markdown(f"**Formula {idx + 1}** (Page {formula.get('page', '?')})")
                                                if formula.get("formula"):
                                                    st.code(formula["formula"])
                                                if formula.get("text"):
                                                    st.caption(f"Text: {formula['text']}")
                                                if formula.get("bbox"):
                                                    st.caption(f"📍 Bounding Box: {formula['bbox']}")
                        elif files.get("origin_pdf"):
                            st.markdown("### 📄 Original PDF")
                            display_file(files["origin_pdf"], "pdf")
                        
                        # Extracted Content Section
                        st.subheader("📁 Extracted Content")
                        
                        # Markdown
                        if files.get("markdown"):
                            with st.expander("📝 Extracted Markdown", expanded=True):
                                display_file(files["markdown"], "markdown")
                        
                        # Bounding boxes JSON
                        if files.get("bounding_boxes"):
                            with st.expander("📦 Bounding Boxes JSON (Raw Data)", expanded=False):
                                bboxes = get_bounding_boxes(task_id)
                                if bboxes:
                                    st.json(bboxes)
                        
                        # Images
                        if files.get("images"):
                            st.subheader("🖼️ Extracted Images")
                            img_cols = st.columns(min(3, len(files["images"])))
                            for idx, img_path in enumerate(files["images"]):
                                with img_cols[idx % 3]:
                                    display_file(img_path, "image")
                        
                        # Detected Data Summary by Page
                        if detected_data:
                            st.subheader("📊 Detected Data by Page")
                            
                            detected = detected_data.get("detected_data", {})
                            pages = detected.get("pages", {})
                            
                            if pages:
                                page_tabs = st.tabs([f"Page {p}" for p in sorted(pages.keys())])
                                
                                for tab_idx, page_num in enumerate(sorted(pages.keys())):
                                    with page_tabs[tab_idx]:
                                        page_info = pages[page_num]
                                        st.markdown(f"**Page {page_num}** ({page_info.get('width', 0)} x {page_info.get('height', 0)} px)")
                                        
                                        elements = page_info.get("elements", [])
                                        
                                        # Group by type
                                        text_elements = [e for e in elements if e.get("type") == "text"]
                                        image_elements = [e for e in elements if e.get("type") == "image"]
                                        table_elements = [e for e in elements if e.get("type") == "table"]
                                        formula_elements = [e for e in elements if e.get("type") == "formula"]
                                        
                                        if text_elements:
                                            st.markdown(f"**Text Blocks ({len(text_elements)})**")
                                            for elem in text_elements[:5]:  # Show first 5
                                                text = elem.get("text", "")
                                                if len(text) > 100:
                                                    st.code(text[:100] + "...")
                                                else:
                                                    st.code(text)
                                                if elem.get("bbox"):
                                                    st.caption(f"📍 {elem['bbox']}")
                                        
                                        if image_elements:
                                            st.markdown(f"**Images ({len(image_elements)})**")
                                            for elem in image_elements[:3]:  # Show first 3
                                                st.caption(f"Image: {elem.get('image_path', 'N/A')}")
                                                if elem.get("bbox"):
                                                    st.caption(f"📍 {elem['bbox']}")
                                        
                                        if table_elements:
                                            st.markdown(f"**Tables ({len(table_elements)})**")
                                            for elem in table_elements[:2]:  # Show first 2
                                                st.caption(f"Table with {len(elem.get('table_data', []))} rows")
                                                if elem.get("bbox"):
                                                    st.caption(f"📍 {elem['bbox']}")
                                        
                                        if formula_elements:
                                            st.markdown(f"**Formulas ({len(formula_elements)})**")
                                            for elem in formula_elements[:3]:  # Show first 3
                                                st.code(elem.get("formula", ""))
                                                if elem.get("bbox"):
                                                    st.caption(f"📍 {elem['bbox']}")
                
                elif status["status"] == "failed":
                    st.error(f"❌ Processing failed: {status.get('error', 'Unknown error')}")
            else:
                st.warning("Could not retrieve status. Please check the task ID.")

with tab3:
    st.header("📋 All Processed Documents")
    
    if st.button("🔄 Refresh List", key="refresh_list_btn"):
        st.rerun()
    
    tasks_data = list_all_tasks()
    
    if tasks_data and tasks_data.get("tasks"):
        total = tasks_data.get("total", 0)
        tasks = tasks_data.get("tasks", [])
        
        st.info(f"Found {total} processed document(s)")
        
        # Filter options
        col1, col2 = st.columns([3, 1])
        with col1:
            status_filter = st.selectbox(
                "Filter by Status",
                ["All", "completed", "processing", "failed", "pending"],
                index=0
            )
        with col2:
            search_term = st.text_input("🔍 Search Task ID", "")
        
        # Filter tasks
        filtered_tasks = tasks
        if status_filter != "All":
            filtered_tasks = [t for t in filtered_tasks if t.get("status") == status_filter]
        if search_term:
            filtered_tasks = [t for t in filtered_tasks if search_term.lower() in t.get("task_id", "").lower()]
        
        if filtered_tasks:
            st.markdown(f"**Showing {len(filtered_tasks)} of {total} document(s)**")
            
            # Display tasks in a list
            for task in filtered_tasks:
                task_id = task.get("task_id", "")
                status = task.get("status", "unknown")
                progress = task.get("progress", 0.0)
                message = task.get("message", "")
                
                # Status color
                status_colors = {
                    "completed": "🟢",
                    "processing": "🟡",
                    "failed": "🔴",
                    "pending": "⚪"
                }
                status_icon = status_colors.get(status, "⚪")
                
                with st.container():
                    col1, col2, col3, col4 = st.columns([3, 1, 1, 1])
                    
                    with col1:
                        # Clickable task ID
                        if st.button(f"{status_icon} **{task_id}**", key=f"view_{task_id}", use_container_width=True):
                            st.session_state.current_task_id = task_id
                            st.session_state.task_started = True
                            st.session_state.show_view_notification = True
                            st.success(f"✅ Task {task_id} selected! Please switch to '📊 Results' tab to view details.")
                            st.rerun()
                        
                        if status == "processing":
                            st.progress(progress / 100.0)
                        st.caption(f"Status: {status.upper()} | {message}")
                    
                    with col2:
                        if status == "completed":
                            if st.button("👁️ View", key=f"view_btn_{task_id}"):
                                st.session_state.current_task_id = task_id
                                st.session_state.task_started = True
                                st.session_state.show_view_notification = True
                                st.success(f"✅ Task {task_id} selected! Please switch to '📊 Results' tab to view details.")
                                st.rerun()
                    
                    with col3:
                        if status == "completed":
                            zip_data = download_zip(task_id)
                            if zip_data:
                                st.download_button(
                                    "📦 ZIP",
                                    data=zip_data,
                                    file_name=f"mineru_results_{task_id}.zip",
                                    mime="application/zip",
                                    key=f"zip_{task_id}"
                                )
                    
                    with col4:
                        if st.button("🗑️ Delete", key=f"delete_{task_id}", type="secondary"):
                            if delete_task(task_id):
                                st.success(f"✅ Deleted task: {task_id}")
                                st.rerun()
                    
                    st.divider()
        else:
            st.warning("No documents found matching the filters.")
    elif tasks_data:
        st.info("No processed documents found. Upload a document to get started!")
    else:
        st.error("Could not load task list. Please check API connection.")


# Footer
st.markdown("---")
st.caption("MinerU Document Processor - Standalone extraction tool with visualization")
