# Testing Collections API - Quick Reference

## Prerequisites

**IMPORTANT**: Make sure you're running the server with collection support:

```bash
# Stop the current server (Ctrl+C), then run:
python run_web_ui_with_collections.py
```

Wait for the server to start and you should see:
```
✅ Collection support enabled!
📖 Available endpoints:
   - GET  /collections/list - List all collections
   ...
```

## Quick Test Commands

### 1. List Collections

```bash
curl http://localhost:9621/collections/list | python3 -m json.tool
```

### 2. Insert Text to Physics Collection

```bash
curl -X POST http://localhost:9621/collections/physics/text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Quantum mechanics is a fundamental theory in physics that describes the physical properties of nature at the scale of atoms and subatomic particles. Key concepts include wave-particle duality, uncertainty principle, and quantum superposition.",
    "doc_id": "physics_intro_1"
  }' | python3 -m json.tool
```

### 3. Insert Text to Math Collection

```bash
curl -X POST http://localhost:9621/collections/math/text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Calculus is a branch of mathematics that studies continuous change. It has two major branches: differential calculus and integral calculus. The Fundamental Theorem of Calculus connects differentiation and integration.",
    "doc_id": "math_calculus_1"
  }' | python3 -m json.tool
```

### 4. Insert Text to Biology Collection

```bash
curl -X POST http://localhost:9621/collections/biology/text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Cell biology is the study of cells, the basic structural and functional units of all living organisms. DNA carries genetic information. The Central Dogma of Molecular Biology states: DNA → RNA → Protein.",
    "doc_id": "biology_cells_1"
  }' | python3 -m json.tool
```

**Wait 3-5 seconds after each insert for processing to complete.**

### 5. Query Physics Collection

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is quantum mechanics?",
    "collection": "physics",
    "mode": "hybrid"
  }' | python3 -m json.tool
```

### 6. Query Math Collection

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is calculus?",
    "collection": "math",
    "mode": "hybrid"
  }' | python3 -m json.tool
```

### 7. Query Biology Collection

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the central dogma of molecular biology?",
    "collection": "biology",
    "mode": "hybrid"
  }' | python3 -m json.tool
```

### 8. Query Multiple Collections (Combine)

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How does mathematics relate to quantum mechanics?",
    "collections": ["physics", "math"],
    "mode": "hybrid",
    "merge_strategy": "combine"
  }' | python3 -m json.tool
```

### 9. Query Multiple Collections (Synthesize)

```bash
curl -X POST http://localhost:9621/collections/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "How do physics, mathematics, and biology intersect?",
    "collections": ["physics", "math", "biology"],
    "mode": "hybrid",
    "merge_strategy": "synthesize"
  }' | python3 -m json.tool
```

### 10. Get Collection Info

```bash
# Physics
curl http://localhost:9621/collections/physics/info | python3 -m json.tool

# Math
curl http://localhost:9621/collections/math/info | python3 -m json.tool

# Biology
curl http://localhost:9621/collections/biology/info | python3 -m json.tool
```

### 11. Upload File to Collection

```bash
# Upload a PDF to physics collection
curl -X POST http://localhost:9621/collections/physics/upload \
  -F "file=@test_data/physics_content.txt" | python3 -m json.tool

# Upload a PDF to math collection
curl -X POST http://localhost:9621/collections/math/upload \
  -F "file=@test_data/math_content.txt" | python3 -m json.tool

# Upload a PDF to biology collection
curl -X POST http://localhost:9621/collections/biology/upload \
  -F "file=@test_data/biology_content.txt" | python3 -m json.tool
```

## Automated Test Script

Run the comprehensive test script:

```bash
python3 test_collections.py
```

This will:
1. List all collections
2. Insert text to physics, math, and biology collections
3. Query each collection individually
4. Query multiple collections together
5. Get collection information
6. Test file uploads

## Expected Results

### After Inserting Text:
- Collections should appear in `/collections/list`
- Each collection should have its own isolated knowledge base
- Queries should return relevant answers from the specific collection

### After Querying:
- Single collection queries return answers from that collection only
- Multiple collection queries (combine) return concatenated results
- Multiple collection queries (synthesize) return LLM-synthesized unified answers

## Troubleshooting

### "Not Found" Error
- Make sure you're running `run_web_ui_with_collections.py` (not `run_web_ui.py`)
- Check that the server started successfully and shows "✅ Collection support enabled!"

### Empty Query Results
- Wait a few seconds after inserting text (processing takes time)
- Check collection info to see if documents were processed
- Try different query modes: `local`, `global`, `hybrid`, `mix`

### Collection Not Found
- Collections are created automatically on first insert/upload
- Check `/collections/list` to see available collections

