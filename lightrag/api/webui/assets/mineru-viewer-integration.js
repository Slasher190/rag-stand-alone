/**
 * MinerU Viewer Integration for LightRAG Web UI
 * This script extends the existing LightRAG web UI with MinerU extraction viewer functionality
 */

(function() {
    'use strict';

    // Wait for the React app to load
    function waitForReactApp() {
        return new Promise((resolve) => {
            const checkInterval = setInterval(() => {
                const root = document.getElementById('root');
                if (root && root.children.length > 0) {
                    clearInterval(checkInterval);
                    resolve();
                }
            }, 100);
        });
    }

    // Create MinerU Viewer Component
    function createMinerUViewer() {
        const viewerHTML = `
            <div id="mineru-viewer-container" style="display: none; padding: 20px; max-width: 1400px; margin: 0 auto; position: relative; z-index: 9999;">
                <div style="background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                    <h2 style="margin-bottom: 15px; color: #2c3e50;">🔍 MinerU Extraction Viewer</h2>
                    
                    <!-- Document List Section -->
                    <div style="margin-bottom: 20px;">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h3 style="margin: 0; color: #2c3e50; font-size: 16px;">Documents</h3>
                            <button id="mineru-refresh-docs" style="padding: 6px 12px; background: #95a5a6; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 12px;">
                                🔄 Refresh
                            </button>
                        </div>
                        <div id="mineru-docs-loading" style="padding: 20px; text-align: center; color: #7f8c8d; display: none;">
                            Loading documents...
                        </div>
                        <div id="mineru-docs-list" style="max-height: 300px; overflow-y: auto; border: 1px solid #ddd; border-radius: 4px; background: #f8f9fa;">
                            <!-- Documents will be listed here -->
                        </div>
                    </div>

                    <!-- Manual Input (Optional) -->
                    <details style="margin-bottom: 15px;">
                        <summary style="cursor: pointer; color: #7f8c8d; font-size: 14px; padding: 8px;">Manual Document ID Input</summary>
                        <div style="display: flex; gap: 10px; margin-top: 10px;">
                            <input type="text" id="mineru-doc-id" placeholder="Enter Document ID (e.g., doc-abc123)" 
                                   style="flex: 1; padding: 10px; border: 1px solid #ddd; border-radius: 4px; font-size: 14px;">
                            <button id="mineru-load-btn" style="padding: 10px 20px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 14px;">
                                Load Extraction
                            </button>
                        </div>
                    </details>

                    <div id="mineru-progress" style="display: none;">
                        <div style="width: 100%; height: 20px; background: #ecf0f1; border-radius: 10px; overflow: hidden; margin-bottom: 10px;">
                            <div id="mineru-progress-fill" style="height: 100%; background: linear-gradient(90deg, #3498db, #2ecc71); width: 0%; transition: width 0.3s ease; display: flex; align-items: center; justify-content: center; color: white; font-size: 12px; font-weight: bold;">0%</div>
                        </div>
                        <div id="mineru-status" style="padding: 10px; background: #ecf0f1; border-radius: 4px; font-size: 14px;">Initializing...</div>
                    </div>
                </div>

                <div id="mineru-error" style="display: none; padding: 15px; background: #f8d7da; color: #721c24; border-radius: 4px; margin-bottom: 20px;"></div>

                <div id="mineru-content" style="display: none; display: grid; grid-template-columns: 1fr 400px; gap: 20px;">
                    <div style="background: white; border-radius: 8px; padding: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                        <h3 style="margin-bottom: 15px; color: #2c3e50; font-size: 18px;">Document Viewer</h3>
                        <div style="display: flex; gap: 10px; margin-bottom: 15px;">
                            <button class="mineru-pdf-btn active" data-pdf="layout" style="padding: 8px 16px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 13px;">Layout PDF</button>
                            <button class="mineru-pdf-btn" data-pdf="span" style="padding: 8px 16px; background: #95a5a6; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 13px;">Span PDF</button>
                            <button class="mineru-pdf-btn" data-pdf="origin" style="padding: 8px 16px; background: #95a5a6; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 13px;">Original PDF</button>
                        </div>
                        <div id="mineru-pdf-container" style="position: relative; border: 1px solid #ddd; border-radius: 4px; overflow: auto; background: #f9f9f9; min-height: 600px; max-height: 80vh;"></div>
                    </div>

                    <div style="background: white; border-radius: 8px; padding: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); max-height: 80vh; overflow-y: auto;">
                        <h3 style="margin-bottom: 15px; color: #2c3e50; font-size: 18px;">Extracted Content</h3>
                        <div id="mineru-text-list"></div>
                    </div>
                </div>
            </div>
        `;
        return viewerHTML;
    }

    // Initialize MinerU Viewer
    async function initMinerUViewer() {
        await waitForReactApp();
        
        // Try to find the main container and add our viewer
        const root = document.getElementById('root');
        if (!root) return;

        // Create a container for MinerU viewer - append to body for better visibility
        let container = document.getElementById('mineru-viewer-wrapper');
        if (!container) {
            container = document.createElement('div');
            container.id = 'mineru-viewer-wrapper';
            container.innerHTML = createMinerUViewer();
            // Insert at the beginning of root or append to body
            if (root.firstChild) {
                root.insertBefore(container, root.firstChild);
            } else {
                root.appendChild(container);
            }
        }

        // Setup event listeners
        setupEventListeners();
    }

    function setupEventListeners() {
        const loadBtn = document.getElementById('mineru-load-btn');
        const docIdInput = document.getElementById('mineru-doc-id');
        const refreshBtn = document.getElementById('mineru-refresh-docs');
        const pdfButtons = document.querySelectorAll('.mineru-pdf-btn');

        if (loadBtn) {
            loadBtn.addEventListener('click', loadExtraction);
        }

        if (docIdInput) {
            docIdInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    loadExtraction();
                }
            });
        }

        if (refreshBtn) {
            refreshBtn.addEventListener('click', loadDocumentsList);
        }

        pdfButtons.forEach(btn => {
            btn.addEventListener('click', (e) => {
                const pdfType = e.target.dataset.pdf;
                showPDF(pdfType);
                pdfButtons.forEach(b => {
                    b.style.background = '#95a5a6';
                    b.classList.remove('active');
                });
                e.target.style.background = '#3498db';
                e.target.classList.add('active');
            });
        });

        // Load documents list when viewer is opened
        const container = document.getElementById('mineru-viewer-container');
        if (container) {
            const observer = new MutationObserver((mutations) => {
                mutations.forEach((mutation) => {
                    if (mutation.type === 'attributes' && mutation.attributeName === 'style') {
                        const isVisible = container.style.display !== 'none';
                        if (isVisible) {
                            loadDocumentsList();
                        }
                    }
                });
            });
            observer.observe(container, { attributes: true, attributeFilter: ['style'] });
        }
    }

    async function loadDocumentsList() {
        const docsList = document.getElementById('mineru-docs-list');
        const loadingEl = document.getElementById('mineru-docs-loading');
        
        if (!docsList || !loadingEl) return;

        loadingEl.style.display = 'block';
        docsList.innerHTML = '';

        try {
            const response = await fetch('/documents?limit=1000');
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}`);
            }

            const data = await response.json();
            const documents = data.documents || [];

            if (documents.length === 0) {
                docsList.innerHTML = '<div style="padding: 20px; text-align: center; color: #7f8c8d;">No documents found</div>';
                loadingEl.style.display = 'none';
                return;
            }

            // Group by status
            const grouped = {
                processed: [],
                processing: [],
                failed: [],
                pending: []
            };

            documents.forEach(doc => {
                const status = doc.status || 'unknown';
                if (grouped[status]) {
                    grouped[status].push(doc);
                } else {
                    grouped.processed.push(doc);
                }
            });

            let html = '';
            
            // Processed documents
            if (grouped.processed.length > 0) {
                html += `<div style="padding: 10px; background: #d4edda; border-bottom: 1px solid #c3e6cb; font-weight: bold; color: #155724;">✅ Processed (${grouped.processed.length})</div>`;
                grouped.processed.forEach(doc => {
                    html += createDocItem(doc);
                });
            }

            // Processing documents
            if (grouped.processing.length > 0) {
                html += `<div style="padding: 10px; background: #fff3cd; border-bottom: 1px solid #ffeaa7; font-weight: bold; color: #856404;">⏳ Processing (${grouped.processing.length})</div>`;
                grouped.processing.forEach(doc => {
                    html += createDocItem(doc);
                });
            }

            // Failed documents
            if (grouped.failed.length > 0) {
                html += `<div style="padding: 10px; background: #f8d7da; border-bottom: 1px solid #f5c6cb; font-weight: bold; color: #721c24;">❌ Failed (${grouped.failed.length})</div>`;
                grouped.failed.forEach(doc => {
                    html += createDocItem(doc);
                });
            }

            // Pending documents
            if (grouped.pending.length > 0) {
                html += `<div style="padding: 10px; background: #e2e3e5; border-bottom: 1px solid #d6d8db; font-weight: bold; color: #383d41;">⏸️ Pending (${grouped.pending.length})</div>`;
                grouped.pending.forEach(doc => {
                    html += createDocItem(doc);
                });
            }

            docsList.innerHTML = html;

            // Add click handlers
            docsList.querySelectorAll('.mineru-doc-item').forEach(item => {
                item.addEventListener('click', () => {
                    const docId = item.dataset.docId;
                    if (docId) {
                        document.getElementById('mineru-doc-id').value = docId;
                        loadExtraction();
                    }
                });
            });

        } catch (error) {
            docsList.innerHTML = `<div style="padding: 20px; color: #721c24;">Error loading documents: ${error.message}</div>`;
        } finally {
            loadingEl.style.display = 'none';
        }
    }

    function createDocItem(doc) {
        const status = doc.status || 'unknown';
        const statusColors = {
            processed: '#d4edda',
            processing: '#fff3cd',
            failed: '#f8d7da',
            pending: '#e2e3e5'
        };
        const statusIcons = {
            processed: '✅',
            processing: '⏳',
            failed: '❌',
            pending: '⏸️'
        };
        const bgColor = statusColors[status] || '#f8f9fa';
        const icon = statusIcons[status] || '📄';
        
        const fileName = doc.file_path || doc.id || 'Unknown';
        const shortId = doc.id ? doc.id.substring(0, 20) + (doc.id.length > 20 ? '...' : '') : 'N/A';
        const date = doc.updated_at || doc.created_at || '';
        const shortDate = date ? new Date(date).toLocaleDateString() : '';

        return `
            <div class="mineru-doc-item" data-doc-id="${doc.id}" 
                 style="padding: 12px; border-bottom: 1px solid #ddd; cursor: pointer; transition: all 0.2s; background: white;"
                 onmouseover="this.style.background='#e9ecef'; this.style.transform='translateX(3px)'"
                 onmouseout="this.style.background='white'; this.style.transform='translateX(0)'">
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span style="font-size: 18px;">${icon}</span>
                    <div style="flex: 1; min-width: 0;">
                        <div style="font-weight: 500; color: #2c3e50; margin-bottom: 4px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="${fileName}">
                            ${escapeHtml(fileName)}
                        </div>
                        <div style="font-size: 11px; color: #7f8c8d;">
                            ID: ${shortId} ${shortDate ? '| ' + shortDate : ''}
                        </div>
                    </div>
                    <button onclick="event.stopPropagation(); window.loadMineruDoc('${doc.id}')" 
                            style="padding: 6px 12px; background: #3498db; color: white; border: none; border-radius: 4px; cursor: pointer; font-size: 12px; white-space: nowrap;">
                        Load
                    </button>
                </div>
            </div>
        `;
    }

    window.loadMineruDoc = function(docId) {
        document.getElementById('mineru-doc-id').value = docId;
        loadExtraction();
    };

    let currentExtraction = null;
    let currentPDF = 'layout';
    let selectedBbox = null;

    async function loadExtraction() {
        const docId = document.getElementById('mineru-doc-id').value.trim();
        if (!docId) {
            showError('Please enter a document ID');
            return;
        }

        const errorEl = document.getElementById('mineru-error');
        const progressEl = document.getElementById('mineru-progress');
        const contentEl = document.getElementById('mineru-content');
        const container = document.getElementById('mineru-viewer-container');

        errorEl.style.display = 'none';
        errorEl.innerHTML = '';
        progressEl.style.display = 'block';
        contentEl.style.display = 'none';
        container.style.display = 'block';

        try {
            // Check progress
            await checkProgress(docId);
            
            // Load extraction data
            const response = await fetch(`/documents/${docId}/mineru/extraction`);
            if (!response.ok) {
                if (response.status === 404) {
                    showError('Extraction not found. The document may still be processing.');
                    return;
                }
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            currentExtraction = await response.json();
            renderExtraction();
            
        } catch (error) {
            showError(`Error loading extraction: ${error.message}`);
        }
    }

    async function checkProgress(docId) {
        const response = await fetch(`/documents/${docId}/mineru/progress`);
        if (!response.ok) return;
        
        const progress = await response.json();
        const statusEl = document.getElementById('mineru-status');
        const progressFill = document.getElementById('mineru-progress-fill');
        
        statusEl.className = 'status ' + progress.status;
        statusEl.textContent = `Status: ${progress.status} | Progress: ${progress.progress}%`;
        statusEl.style.background = progress.status === 'processed' ? '#d4edda' : 
                                   progress.status === 'processing' ? '#fff3cd' : '#ecf0f1';
        statusEl.style.color = progress.status === 'processed' ? '#155724' : 
                              progress.status === 'processing' ? '#856404' : '#333';
        progressFill.style.width = progress.progress + '%';
        progressFill.textContent = progress.progress + '%';
        
        if (progress.status === 'processing') {
            setTimeout(() => checkProgress(docId), 2000);
        }
    }

    function renderExtraction() {
        if (!currentExtraction) return;

        document.getElementById('mineru-progress').style.display = 'none';
        document.getElementById('mineru-content').style.display = 'grid';

        showPDF(currentPDF);
        renderTextList();
    }

    function showPDF(type) {
        currentPDF = type;
        const container = document.getElementById('mineru-pdf-container');
        const pdfs = currentExtraction.files?.pdfs || {};
        const pdfPath = pdfs[type];

        if (!pdfPath) {
            container.innerHTML = '<div style="padding: 20px; text-align: center; color: #7f8c8d;">PDF not available</div>';
            return;
        }

        const contentList = currentExtraction.files?.content_list || [];
        const images = currentExtraction.files?.images || [];
        
        if (images.length > 0 && contentList.length > 0) {
            renderImageWithBboxes(container, images[0], contentList);
        } else {
            container.innerHTML = '<div style="padding: 20px; text-align: center; color: #7f8c8d;">No visualization available</div>';
        }
    }

    function renderImageWithBboxes(container, imagePath, contentList) {
        container.innerHTML = '';
        
        const img = document.createElement('img');
        img.src = `/files/${imagePath}`;
        img.style.maxWidth = '100%';
        img.style.height = 'auto';
        
        img.onload = function() {
            const pageDiv = document.createElement('div');
            pageDiv.style.position = 'relative';
            pageDiv.style.display = 'inline-block';
            
            pageDiv.appendChild(img);
            
            contentList.forEach((item, index) => {
                if (item.bbox && item.page_idx === 0) {
                    const bbox = item.bbox;
                    const overlay = document.createElement('div');
                    overlay.style.position = 'absolute';
                    overlay.style.left = bbox[0] + 'px';
                    overlay.style.top = bbox[1] + 'px';
                    overlay.style.width = (bbox[2] - bbox[0]) + 'px';
                    overlay.style.height = (bbox[3] - bbox[1]) + 'px';
                    overlay.style.border = '2px solid ' + (item.type === 'text' ? '#3498db' : item.type === 'image' ? '#e74c3c' : '#9b59b6');
                    overlay.style.background = 'rgba(' + (item.type === 'text' ? '52, 152, 219' : item.type === 'image' ? '231, 76, 60' : '155, 89, 182') + ', 0.1)';
                    overlay.style.cursor = 'pointer';
                    overlay.title = item.type + (item.text ? ': ' + item.text.substring(0, 50) : '');
                    overlay.onclick = () => selectBbox(index);
                    if (selectedBbox === index) {
                        overlay.style.borderWidth = '3px';
                    }
                    pageDiv.appendChild(overlay);
                }
            });
            
            container.appendChild(pageDiv);
        };
        
        img.onerror = function() {
            container.innerHTML = '<div style="padding: 20px; color: #721c24;">Failed to load image</div>';
        };
    }

    function renderTextList() {
        const container = document.getElementById('mineru-text-list');
        const contentList = currentExtraction.files?.content_list || [];
        
        if (contentList.length === 0) {
            container.innerHTML = '<div style="padding: 20px; color: #7f8c8d;">No extracted content available</div>';
            return;
        }

        container.innerHTML = contentList.map((item, index) => {
            const typeClass = item.type || 'text';
            const text = item.text || item.image_caption?.join(' ') || 'No text';
            const isActive = selectedBbox === index;
            return `
                <div class="mineru-text-item" data-index="${index}" style="padding: 12px; margin-bottom: 10px; border-left: 3px solid ${isActive ? '#2ecc71' : '#3498db'}; background: ${isActive ? '#d4edda' : '#f8f9fa'}; border-radius: 4px; cursor: pointer; transition: all 0.2s;" onclick="window.selectMineruBbox(${index})">
                    <span style="display: inline-block; padding: 2px 8px; background: ${typeClass === 'text' ? '#3498db' : typeClass === 'image' ? '#e74c3c' : '#9b59b6'}; color: white; border-radius: 3px; font-size: 11px; margin-right: 8px;">${typeClass.toUpperCase()}</span>
                    <span style="font-size: 12px; color: #7f8c8d;">Page ${(item.page_idx || 0) + 1}</span>
                    <div style="margin-top: 8px; color: #555; line-height: 1.5;">${escapeHtml(text.substring(0, 200))}${text.length > 200 ? '...' : ''}</div>
                </div>
            `;
        }).join('');
    }

    function selectBbox(index) {
        selectedBbox = index;
        renderTextList();
        showPDF(currentPDF);
    }

    window.selectMineruBbox = selectBbox;

    function showError(message) {
        const container = document.getElementById('mineru-error');
        container.style.display = 'block';
        container.textContent = message;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    // Add floating toggle button
    function addFloatingButton() {
        // Create a floating button that's always visible
        const floatingBtn = document.createElement('button');
        floatingBtn.id = 'mineru-floating-btn';
        floatingBtn.innerHTML = '🔍 MinerU';
        floatingBtn.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background: linear-gradient(135deg, #3498db, #2ecc71);
            color: white;
            border: none;
            cursor: pointer;
            font-size: 20px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            z-index: 10000;
            transition: all 0.3s ease;
        `;
        floatingBtn.onmouseover = () => {
            floatingBtn.style.transform = 'scale(1.1)';
            floatingBtn.style.boxShadow = '0 6px 16px rgba(0,0,0,0.4)';
        };
        floatingBtn.onmouseout = () => {
            floatingBtn.style.transform = 'scale(1)';
            floatingBtn.style.boxShadow = '0 4px 12px rgba(0,0,0,0.3)';
        };
        floatingBtn.onclick = () => {
            const container = document.getElementById('mineru-viewer-container');
            if (container) {
                const isVisible = container.style.display !== 'none';
                container.style.display = isVisible ? 'none' : 'block';
                if (!isVisible) {
                    container.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }
        };
        document.body.appendChild(floatingBtn);
    }

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            initMinerUViewer();
            addFloatingButton();
        });
    } else {
        initMinerUViewer();
        addFloatingButton();
    }

})();

