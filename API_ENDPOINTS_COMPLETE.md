# Complete API Endpoints List

## ✅ All Document & Graph Endpoints Implemented

### Document Management Endpoints (9 endpoints)

1. ✅ `POST /documents/upload` - Upload a document
2. ✅ `POST /documents/text` - Insert text content
3. ✅ `GET /documents` - List all documents (with filtering)
4. ✅ `POST /documents/paginated` - Get paginated documents with sorting and filtering
5. ✅ `GET /documents/track_status/{track_id}` - Get document processing status
6. ✅ `DELETE /documents/delete_document` - Delete a document
7. ✅ `POST /documents/reprocess` - Reprocess a specific document
8. ✅ `POST /documents/scan` - **NEW** - Scan input directory for new documents
9. ✅ `POST /documents/reprocess_failed` - **NEW** - Reprocess all failed/pending documents

### Graph Management Endpoints (13 endpoints)

1. ✅ `GET /graph/label/list` - Get all graph labels
2. ✅ `GET /graph/label/popular` - **NEW** - Get popular labels by node degree
3. ✅ `GET /graph/label/search` - **NEW** - Search labels with fuzzy matching
4. ✅ `GET /graph/entity/list` - List all entities
5. ✅ `GET /graph/entity/{entity_name}` - Get entity details
6. ✅ `GET /graph/entity/exists` - **NEW** - Check if entity exists
7. ✅ `POST /graph/entity/create` - Create new entity
8. ✅ `POST /graph/entity/edit` - Update entity
9. ✅ `DELETE /graph/entity/{entity_name}` - Delete entity
10. ✅ `POST /graph/entities/merge` - **NEW** - Merge multiple entities into one
11. ✅ `GET /graph/relation/list` - List all relations
12. ✅ `POST /graph/relation/create` - Create new relation
13. ✅ `POST /graph/relation/edit` - **NEW** - Update relation properties
14. ✅ `DELETE /graph/relation/{source_id}/{target_id}` - Delete relation
15. ✅ `GET /graphs` - Get knowledge graph visualization data

### Query Endpoints (2 endpoints)

1. ✅ `POST /query` - Query with advanced options
2. ✅ `POST /query/stream` - Stream query responses

### Ollama Emulation API (4 endpoints)

1. ✅ `POST /api/chat` - Ollama-compatible chat
2. ✅ `POST /api/generate` - Direct LLM generation
3. ✅ `GET /api/tags` - List available models
4. ✅ `GET /api/version` - Version information

### Utility Endpoints (2 endpoints)

1. ✅ `GET /health` - Health check
2. ✅ `GET /` - Redirect to WebUI

## 📊 Total: 30 API Endpoints

## 🆕 Newly Added Endpoints

### Document Endpoints
- **`POST /documents/scan`**: Scans the input directory for new documents and processes them automatically
- **`POST /documents/reprocess_failed`**: Reprocesses all failed, pending, and abnormally terminated documents

### Graph Endpoints
- **`GET /graph/label/popular`**: Get most connected entities (by node degree)
- **`GET /graph/label/search`**: Fuzzy search for entity labels
- **`GET /graph/entity/exists`**: Check if an entity exists before creating
- **`POST /graph/relation/edit`**: Update relation properties (description, keywords, weight, etc.)
- **`POST /graph/entities/merge`**: Merge duplicate entities while preserving relationships

## 📝 Usage Examples

### Scan for New Documents
```bash
POST /documents/scan
# Response:
{
  "status": "scanning_started",
  "message": "Scanning process has been initiated in the background",
  "track_id": "scan_20250109_123456_abc123"
}
```

### Reprocess Failed Documents
```bash
POST /documents/reprocess_failed
# Response:
{
  "status": "reprocessing_started",
  "message": "Reprocessing of failed documents has been initiated in background",
  "track_id": "retry_20250109_123456_def456"
}
```

### Get Popular Labels
```bash
GET /graph/label/popular?limit=50
# Response: ["Entity1", "Entity2", ...]  # Sorted by connection count
```

### Search Labels
```bash
GET /graph/label/search?q=machine&limit=20
# Response: ["Machine Learning", "Machine Vision", ...]  # Fuzzy matched
```

### Check Entity Exists
```bash
GET /graph/entity/exists?name=Tesla
# Response: {"exists": true}
```

### Edit Relation
```bash
POST /graph/relation/edit
{
  "source_id": "Elon Musk",
  "target_id": "Tesla",
  "updated_data": {
    "description": "Updated CEO relationship",
    "weight": 2.0
  }
}
```

### Merge Entities
```bash
POST /graph/entities/merge
{
  "entities_to_change": ["Elon Msk", "Ellon Musk"],
  "entity_to_change_into": "Elon Musk"
}
# Merges duplicate entities and transfers all relationships
```

## ✅ All Endpoints Verified

All document and graph-related endpoints from the original LightRAG API are now implemented in the standalone server!

