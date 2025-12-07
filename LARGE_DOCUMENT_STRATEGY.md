# Large Document Processing Strategy (800+ Pages)

## Problem Statement

When processing very large PDFs (800+ pages), you may experience:
- **Connection timeouts** (1-2 minutes) with Ollama cloud models
- **Memory issues** during processing
- **Long processing times**
- **Incomplete processing** due to failures

## Recommended Strategy for 800-Page PDFs

### 1. **Optimize Timeout Configuration** ✅ (Already Applied)

Your current configuration in `run_web_ui.py`:
```python
'TIMEOUT': '6000',                    # 100 minutes - main LLM timeout
'DEFAULT_LLM_TIMEOUT': '6000',       
'DEFAULT_EMBEDDING_TIMEOUT': '300',   # 5 minutes
```

**For 800-page PDFs, consider:**
```python
'TIMEOUT': '7200',                    # 120 minutes (2 hours) - for very large documents
'DEFAULT_LLM_TIMEOUT': '7200',       
'DEFAULT_EMBEDDING_TIMEOUT': '600',   # 10 minutes - embeddings can take longer
```

### 2. **Chunking Strategy**

**Current Default:** `CHUNK_SIZE=1200` tokens

**For Large Documents (800 pages):**
```python
'CHUNK_SIZE': '800',                  # Smaller chunks = faster processing per chunk
'CHUNK_OVERLAP_SIZE': '100',          # Maintain context between chunks
```

**Why Smaller Chunks?**
- Faster LLM processing per chunk
- Less memory usage
- Better error recovery (if one chunk fails, others continue)
- More granular progress tracking

### 3. **Concurrency Control**

**Current Configuration:**
```python
'MAX_ASYNC': '4',                     # LLM concurrency
'EMBEDDING_FUNC_MAX_ASYNC': '4',      # Embedding concurrency
'EMBEDDING_BATCH_NUM': '4',            # Embedding batch size
'MAX_PARALLEL_INSERT': '2',            # Document insertion concurrency
```

**For Large Documents - Reduce Concurrency:**
```python
'MAX_ASYNC': '2',                      # Lower LLM concurrency to avoid overwhelming Ollama
'EMBEDDING_FUNC_MAX_ASYNC': '2',       # Lower embedding concurrency
'EMBEDDING_BATCH_NUM': '8',            # Increase batch size for embeddings (more efficient)
'MAX_PARALLEL_INSERT': '1',            # Process one chunk at a time for stability
```

**Why Lower Concurrency?**
- Prevents overwhelming Ollama server
- Reduces connection timeout errors
- More stable processing
- Better error isolation

### 4. **Enable Caching** ✅ (Already Enabled)

```python
'ENABLE_LLM_CACHE': 'true',
'ENABLE_LLM_CACHE_FOR_EXTRACT': 'true',
```

**Benefits:**
- Reduces redundant LLM calls
- Faster processing for similar content
- Lower API costs

### 5. **Connection Retry Strategy**

The system already has automatic retry, but for large documents:

**Recommended Approach:**
1. **Process in Background** - Use the `/documents/upload` endpoint (already async)
2. **Monitor Progress** - Poll `/documents/track_status/{track_id}` every 5-10 seconds
3. **Handle Failures Gracefully** - Failed chunks don't stop entire document processing

### 6. **Processing Strategy: Split Large PDF**

**Option A: Process as Single Document (Recommended for RAG)**
- Upload entire 800-page PDF
- System automatically chunks it
- Process in background
- Monitor via status endpoint

**Option B: Split PDF into Smaller Files (If Option A Fails)**
- Split 800-page PDF into 4-8 smaller files (100-200 pages each)
- Upload each file separately
- Process sequentially or with limited concurrency
- All chunks will be in same knowledge base

### 7. **Recommended Configuration for 800-Page PDF**

Update `run_web_ui.py`:

```python
os.environ.update({
    # ... existing config ...
    
    # Timeout Configuration (Increased for large documents)
    'TIMEOUT': '7200',                    # 120 minutes (2 hours)
    'DEFAULT_LLM_TIMEOUT': '7200',       
    'DEFAULT_EMBEDDING_TIMEOUT': '600',   # 10 minutes
    
    # Chunking Configuration (Smaller chunks for large docs)
    'CHUNK_SIZE': '800',                  # Smaller chunks = faster per chunk
    'CHUNK_OVERLAP_SIZE': '100',          # Maintain context
    
    # Concurrency Configuration (Reduced for stability)
    'MAX_ASYNC': '2',                      # Lower LLM concurrency
    'EMBEDDING_FUNC_MAX_ASYNC': '2',      # Lower embedding concurrency
    'EMBEDDING_BATCH_NUM': '8',            # Larger embedding batches
    'MAX_PARALLEL_INSERT': '1',            # One chunk at a time for stability
    
    # Caching (Already enabled)
    'ENABLE_LLM_CACHE': 'true',
    'ENABLE_LLM_CACHE_FOR_EXTRACT': 'true',
})
```

### 8. **Monitoring and Progress Tracking**

**Check Processing Status:**
```bash
# Get track_id from upload response
curl http://localhost:9621/documents/track_status/{track_id}

# Response shows:
# - Total chunks
# - Processed chunks
# - Failed chunks
# - Progress percentage
```

**Expected Processing Time:**
- **800 pages** ≈ **400-600 chunks** (assuming ~1.5-2 pages per chunk)
- **Per chunk:** ~2-5 minutes (depending on LLM speed)
- **Total time:** ~13-50 hours (with current cloud model)
- **With caching:** Significantly faster for repeated patterns

### 9. **Error Recovery Strategy**

**If Connection Timeout Occurs:**
1. System automatically retries failed chunks
2. Check status endpoint for failed chunks
3. Failed chunks can be reprocessed without re-uploading entire document
4. Processing continues for other chunks

**Manual Recovery:**
```python
# Re-process failed chunks (if API supports it)
# Or re-upload document - system will skip already processed chunks
```

### 10. **Best Practices**

1. **Upload During Off-Hours**
   - Process large documents when system load is low
   - Let it run overnight if needed

2. **Monitor Progress**
   - Check status every 5-10 minutes
   - Watch for failed chunks
   - Don't interrupt processing

3. **Use Background Processing**
   - Always use `/documents/upload` (async)
   - Don't wait for completion
   - Poll status endpoint

4. **Enable Logging**
   - Monitor server logs for errors
   - Check Ollama logs: `ollama logs`
   - Watch for connection issues

5. **Consider Splitting**
   - If single upload fails repeatedly
   - Split into 4-8 smaller files (100-200 pages each)
   - Upload sequentially with delays

### 11. **Alternative: Use Local LLM for Processing**

If cloud model timeouts are persistent:

```python
# Use local LLM for processing (slower but more reliable)
'LLM_MODEL': 'llama3.1:8b',           # Local model
'LLM_BINDING_HOST': 'http://localhost:11434',
```

**Pros:**
- No connection timeouts
- No rate limits
- More reliable

**Cons:**
- Much slower (2-3x slower)
- Requires local GPU for reasonable speed

### 12. **Quick Configuration Update**

To apply these settings, update `run_web_ui.py`:

```python
# Add/update these in os.environ.update():
'CHUNK_SIZE': '800',                    # Smaller chunks
'CHUNK_OVERLAP_SIZE': '100',
'MAX_ASYNC': '2',                       # Lower concurrency
'EMBEDDING_FUNC_MAX_ASYNC': '2',
'EMBEDDING_BATCH_NUM': '8',
'MAX_PARALLEL_INSERT': '1',
'TIMEOUT': '7200',                      # 2 hours
'DEFAULT_LLM_TIMEOUT': '7200',
'DEFAULT_EMBEDDING_TIMEOUT': '600',    # 10 minutes
```

## Summary

**For 800-page PDF processing:**

1. ✅ **Increase timeouts** to 7200s (2 hours)
2. ✅ **Reduce chunk size** to 800 tokens
3. ✅ **Lower concurrency** (MAX_ASYNC=2, MAX_PARALLEL_INSERT=1)
4. ✅ **Enable caching** (already enabled)
5. ✅ **Process in background** and monitor via status endpoint
6. ✅ **Be patient** - 800 pages will take many hours
7. ✅ **Monitor progress** - Check status regularly
8. ✅ **Handle failures gracefully** - System retries automatically

**Expected Timeline:**
- **Upload:** Instant (async)
- **Processing:** 13-50 hours (depending on LLM speed)
- **Monitoring:** Check every 5-10 minutes
- **Completion:** All chunks processed and indexed

The system is designed to handle large documents, but processing 800 pages will take significant time. The key is patience and proper monitoring.

