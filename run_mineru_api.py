#!/usr/bin/env python
"""
Run MinerU API Server
"""

import uvicorn
from mineru_api import app

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=9622,
        log_level="info",
        timeout_keep_alive=600,  # 10 minutes keep-alive for large file uploads
        timeout_graceful_shutdown=30
    )

