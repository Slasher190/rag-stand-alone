"""
LightRAG - Local copy extracted from lightrag-hku package
This is a standalone copy, independent of the original package
"""

# Import main classes - use try/except to handle missing dependencies gracefully
try:
    from .lightrag import LightRAG
except ImportError:
    LightRAG = None

try:
    from .base import LightRAGBase, QueryParam
except (ImportError, ModuleNotFoundError) as e:
    # Only set to None if it's a real import error, not a dependency issue
    # QueryParam is essential, so we should raise if it can't be imported
    import sys
    if "base" in str(e) or "QueryParam" in str(e):
        LightRAGBase = None
        QueryParam = None
    else:
        # Re-raise if it's a dependency issue (like missing dotenv)
        raise

try:
    from .operate import LightRAGOperate
except ImportError:
    LightRAGOperate = None

try:
    from .utils import logger, get_env_value
except ImportError:
    logger = None
    get_env_value = None

__version__ = "0.2.0"
__all__ = [
    "LightRAG",
    "LightRAGBase", 
    "LightRAGOperate",
    "QueryParam",
    "logger",
    "get_env_value",
]

