# RAG-Anything Timeout Configuration Guide

## Problem Analysis

### Root Causes:
1. **Local LLM (`llama3.1:8b`) is extremely slow** - Takes 120+ seconds per request
2. **HTTP client (httpx) timeout** - Default timeout may be lower than configured TIMEOUT
3. **Remote LLM has hourly usage limits** - `qwen3-vl:235b-cloud` on `192.168.31.171:11434`
4. **Remote Embedding is slow** - `bge-m3:latest` on `192.168.31.171:11434` takes 30+ seconds

### Current Configuration:
- **LLM**: `localhost:11434` using `llama3.1:8b` (very slow, but no rate limits)
- **Embedding**: `192.168.31.171:11434` using `bge-m3:latest` (slow, but no rate limits)
- **TIMEOUT**: `1800` seconds (30 minutes)
- **Chunk Size**: `600` tokens (reduced for faster processing)
- **Concurrency**: `MAX_ASYNC=1` (one request at a time)

## Solutions

### Solution 1: Current Configuration (Applied)
✅ **Use Local LLM** - No hourly limits, but very slow
- **Pros**: No rate limits, unlimited usage
- **Cons**: Very slow processing (120+ seconds per chunk)
- **Configuration**: Already applied in `run_web_ui.py`

### Solution 2: Use Remote LLM (if hourly limit resets)
If you need `qwen3-vl:235b-cloud`:
1. Wait for hourly limit to reset
2. Switch back to remote LLM in `run_web_ui.py`
3. Accept that you'll hit limits again

### Solution 3: Optimize Local LLM Performance
1. **Use GPU** - Install Ollama with GPU support (much faster)
2. **Use smaller model** - Try `llama3.1:3b` or `llama3:8b` (faster than `llama3.1:8b`)
3. **Increase system resources** - More RAM/CPU for faster inference

### Solution 4: Use Faster Remote Service
1. Upgrade remote Ollama service to remove hourly limits
2. Use a different LLM service (OpenAI, Anthropic, etc.)
3. Use local LLM for processing, remote only for queries

## Current Timeout Settings

```python
'TIMEOUT': '1800',              # 30 minutes - main LLM timeout
'DEFAULT_LLM_TIMEOUT': '1800',  # 30 minutes - must match TIMEOUT
'DEFAULT_EMBEDDING_TIMEOUT': '180',  # 3 minutes - embedding timeout
'CHUNK_SIZE': '600',            # Smaller chunks for faster processing
'MAX_ASYNC': '1',               # One request at a time
```

## Expected Processing Times

For a document with 18 chunks (like your PDF):
- **Each chunk**: ~2-3 minutes (with local `llama3.1:8b`)
- **Total processing**: ~36-54 minutes
- **With caching**: Much faster for repeated chunks

## Recommendations

1. **Enable LLM Cache** ✅ (Already enabled)
   - Reduces redundant LLM calls
   - Significantly speeds up repeated processing

2. **Process during off-hours**
   - Let it run overnight
   - Processing is slow but will complete

3. **Consider faster model**
   - `llama3.1:3b` - Faster, smaller, good quality
   - Or use GPU-accelerated Ollama

4. **Monitor progress**
   - Check `/documents/pipeline_status` endpoint
   - Watch logs for progress

## ✅ FIX APPLIED: Monkey Patch for httpx Timeout

**Problem**: The Ollama Python library's httpx client has a default read timeout (~5 seconds) that's much shorter than our configured `TIMEOUT` (3600 seconds). This caused `httpx.ReadTimeout` errors even though the LLM was still processing.

**Solution**: Added a monkey patch in `run_web_ui.py` that:
1. Intercepts Ollama client initialization
2. Forces httpx to use the configured `TIMEOUT` value for read operations
3. Applies to both `AsyncClient` and `Client` (sync) versions
4. Runs BEFORE LightRAG imports its modules

**Status**: ✅ Patch applied - should fix timeout errors

## If Timeout Still Occurs

If you still get `httpx.ReadTimeout` errors after applying the patch:
1. Verify the patch is running (check startup logs for "✅ Patched Ollama client timeout")
2. Increase `TIMEOUT` to `7200` (120 minutes) for extremely slow processing
3. Reduce `CHUNK_SIZE` to `300` (very small chunks)
4. Ensure `MAX_ASYNC=1` (single request)
5. Check Ollama logs: `ollama logs`
6. Consider using a faster model or GPU-accelerated Ollama

## Next Steps

1. Restart server with new configuration
2. Try uploading document again
3. Monitor processing - it will be slow but should complete
4. Consider upgrading to GPU-accelerated Ollama for faster processing

