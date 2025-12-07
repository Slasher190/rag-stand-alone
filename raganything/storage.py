"""
Scalable Storage Implementation for RAG-Anything

This module provides storage abstractions for:
- Document storage (S3, MinIO, GCS, Azure)
- Logging (ELK Stack, Cloud Logging)
- Database storage (PostgreSQL, MongoDB)
"""

import os
import logging
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from pathlib import Path
import asyncio
from datetime import datetime

# Document Storage (Optional)
try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
    AWS_AVAILABLE = True
except ImportError:
    AWS_AVAILABLE = False

try:
    from minio import Minio
    from minio.error import S3Error
    MINIO_AVAILABLE = True
except ImportError:
    MINIO_AVAILABLE = False

try:
    from google.cloud import storage as gcs
    GCS_AVAILABLE = True
except ImportError:
    GCS_AVAILABLE = False

try:
    from azure.storage.blob import BlobServiceClient
    AZURE_AVAILABLE = True
except ImportError:
    AZURE_AVAILABLE = False

# Database Storage
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    POSTGRES_AVAILABLE = True
except ImportError:
    POSTGRES_AVAILABLE = False

# MongoDB is required for scalable storage
try:
    import pymongo
    from pymongo import MongoClient
    MONGODB_AVAILABLE = True
except ImportError:
    MONGODB_AVAILABLE = False
    raise ImportError("pymongo is required for scalable storage. Install with: pip install pymongo")

# Logging
try:
    from elasticsearch import Elasticsearch
    ELASTICSEARCH_AVAILABLE = True
except ImportError:
    ELASTICSEARCH_AVAILABLE = False

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False


class DocumentStorage(ABC):
    """Abstract base class for document storage"""
    
    @abstractmethod
    async def upload_file(self, file_path: str, key: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Upload a file to storage and return the storage key"""
        pass
    
    @abstractmethod
    async def download_file(self, key: str, local_path: str) -> str:
        """Download a file from storage to local path"""
        pass
    
    @abstractmethod
    async def delete_file(self, key: str) -> bool:
        """Delete a file from storage"""
        pass
    
    @abstractmethod
    async def file_exists(self, key: str) -> bool:
        """Check if a file exists in storage"""
        pass
    
    @abstractmethod
    async def get_file_url(self, key: str, expires_in: int = 3600) -> str:
        """Get a presigned URL for file access"""
        pass


class S3DocumentStorage(DocumentStorage):
    """AWS S3 document storage implementation"""
    
    def __init__(self, 
                 access_key: str,
                 secret_key: str,
                 region: str,
                 bucket_name: str,
                 endpoint_url: Optional[str] = None):
        if not AWS_AVAILABLE:
            raise ImportError("boto3 is required for S3 storage. Install with: pip install boto3")
        
        self.bucket_name = bucket_name
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            endpoint_url=endpoint_url
        )
        
        # Create bucket if it doesn't exist
        try:
            self.s3_client.head_bucket(Bucket=bucket_name)
        except ClientError:
            self.s3_client.create_bucket(Bucket=bucket_name)
    
    async def upload_file(self, file_path: str, key: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Upload file to S3"""
        try:
            extra_args = {}
            if metadata:
                extra_args['Metadata'] = {str(k): str(v) for k, v in metadata.items()}
            
            self.s3_client.upload_file(file_path, self.bucket_name, key, ExtraArgs=extra_args)
            return f"s3://{self.bucket_name}/{key}"
        except ClientError as e:
            raise Exception(f"Failed to upload file to S3: {e}")
    
    async def download_file(self, key: str, local_path: str) -> str:
        """Download file from S3"""
        try:
            self.s3_client.download_file(self.bucket_name, key, local_path)
            return local_path
        except ClientError as e:
            raise Exception(f"Failed to download file from S3: {e}")
    
    async def delete_file(self, key: str) -> bool:
        """Delete file from S3"""
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=key)
            return True
        except ClientError as e:
            logging.error(f"Failed to delete file from S3: {e}")
            return False
    
    async def file_exists(self, key: str) -> bool:
        """Check if file exists in S3"""
        try:
            self.s3_client.head_object(Bucket=self.bucket_name, Key=key)
            return True
        except ClientError:
            return False
    
    async def get_file_url(self, key: str, expires_in: int = 3600) -> str:
        """Get presigned URL for S3 file"""
        try:
            return self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': key},
                ExpiresIn=expires_in
            )
        except ClientError as e:
            raise Exception(f"Failed to generate presigned URL: {e}")


class MinIODocumentStorage(DocumentStorage):
    """MinIO document storage implementation"""
    
    def __init__(self,
                 endpoint: str,
                 access_key: str,
                 secret_key: str,
                 bucket_name: str,
                 secure: bool = True):
        if not MINIO_AVAILABLE:
            raise ImportError("minio is required for MinIO storage. Install with: pip install minio")
        
        self.bucket_name = bucket_name
        self.minio_client = Minio(
            endpoint,
            access_key=access_key,
            secret_key=secret_key,
            secure=secure
        )
        
        # Create bucket if it doesn't exist
        if not self.minio_client.bucket_exists(bucket_name):
            self.minio_client.make_bucket(bucket_name)
    
    async def upload_file(self, file_path: str, key: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Upload file to MinIO"""
        try:
            self.minio_client.fput_object(
                self.bucket_name,
                key,
                file_path,
                metadata=metadata
            )
            return f"minio://{self.bucket_name}/{key}"
        except S3Error as e:
            raise Exception(f"Failed to upload file to MinIO: {e}")
    
    async def download_file(self, key: str, local_path: str) -> str:
        """Download file from MinIO"""
        try:
            self.minio_client.fget_object(self.bucket_name, key, local_path)
            return local_path
        except S3Error as e:
            raise Exception(f"Failed to download file from MinIO: {e}")
    
    async def delete_file(self, key: str) -> bool:
        """Delete file from MinIO"""
        try:
            self.minio_client.remove_object(self.bucket_name, key)
            return True
        except S3Error as e:
            logging.error(f"Failed to delete file from MinIO: {e}")
            return False
    
    async def file_exists(self, key: str) -> bool:
        """Check if file exists in MinIO"""
        try:
            self.minio_client.stat_object(self.bucket_name, key)
            return True
        except S3Error:
            return False
    
    async def get_file_url(self, key: str, expires_in: int = 3600) -> str:
        """Get presigned URL for MinIO file"""
        try:
            return self.minio_client.presigned_get_object(
                self.bucket_name,
                key,
                expires=datetime.timedelta(seconds=expires_in)
            )
        except S3Error as e:
            raise Exception(f"Failed to generate presigned URL: {e}")


class CloudLoggingHandler(logging.Handler):
    """Cloud logging handler for external log storage"""
    
    def __init__(self, storage_type: str, **kwargs):
        super().__init__()
        self.storage_type = storage_type
        self.kwargs = kwargs
        self._setup_handler()
    
    def _setup_handler(self):
        """Setup the appropriate logging handler"""
        if self.storage_type == "elasticsearch" and ELASTICSEARCH_AVAILABLE:
            self.es_client = Elasticsearch([self.kwargs.get('url', 'http://localhost:9200')])
        elif self.storage_type == "redis" and REDIS_AVAILABLE:
            self.redis_client = redis.Redis.from_url(self.kwargs.get('url', 'redis://localhost:6379'))
        else:
            raise ValueError(f"Unsupported storage type: {self.storage_type}")
    
    def emit(self, record):
        """Emit log record to cloud storage"""
        try:
            from datetime import datetime, timezone
            log_entry = {
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'level': record.levelname,
                'message': record.getMessage(),
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno,
                'logger': record.name
            }
            
            if self.storage_type == "elasticsearch":
                self.es_client.index(
                    index=f"raganything-logs-{datetime.now(timezone.utc).strftime('%Y.%m.%d')}",
                    body=log_entry
                )
            elif self.storage_type == "redis":
                self.redis_client.lpush("raganything:logs", str(log_entry))
                
        except Exception as e:
            # Fallback to console if cloud logging fails
            print(f"Cloud logging failed: {e}")


class DatabaseStorage:
    """Database storage for application metadata"""
    
    def __init__(self, db_type: str, **kwargs):
        self.db_type = db_type
        self.kwargs = kwargs
        self._setup_connection()
    
    def _setup_connection(self):
        """Setup database connection"""
        if self.db_type == "postgresql" and POSTGRES_AVAILABLE:
            self.connection = psycopg2.connect(
                host=self.kwargs.get('host', 'localhost'),
                port=self.kwargs.get('port', 5432),
                user=self.kwargs.get('user', 'postgres'),
                password=self.kwargs.get('password', ''),
                database=self.kwargs.get('database', 'raganything')
            )
        elif self.db_type == "mongodb" and MONGODB_AVAILABLE:
            self.client = MongoClient(self.kwargs.get('uri', 'mongodb://localhost:27017/'))
            self.db = self.client[self.kwargs.get('database', 'raganything')]
        else:
            raise ValueError(f"Unsupported database type: {self.db_type}")
    
    async def store_document_metadata(self, doc_id: str, metadata: Dict[str, Any]) -> bool:
        """Store document metadata"""
        try:
            if self.db_type == "postgresql":
                with self.connection.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO document_metadata (doc_id, metadata, created_at)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (doc_id) DO UPDATE SET
                        metadata = EXCLUDED.metadata,
                        updated_at = %s
                    """, (doc_id, str(metadata), datetime.datetime.now(), datetime.datetime.now()))
                    self.connection.commit()
            elif self.db_type == "mongodb":
                self.db.document_metadata.update_one(
                    {"doc_id": doc_id},
                    {"$set": {"metadata": metadata, "updated_at": datetime.datetime.now()}},
                    upsert=True
                )
            return True
        except Exception as e:
            logging.error(f"Failed to store document metadata: {e}")
            return False
    
    async def get_document_metadata(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get document metadata"""
        try:
            if self.db_type == "postgresql":
                with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                    cursor.execute("SELECT metadata FROM document_metadata WHERE doc_id = %s", (doc_id,))
                    result = cursor.fetchone()
                    return result['metadata'] if result else None
            elif self.db_type == "mongodb":
                result = self.db.document_metadata.find_one({"doc_id": doc_id})
                return result['metadata'] if result else None
        except Exception as e:
            logging.error(f"Failed to get document metadata: {e}")
            return None


class ScalableStorageManager:
    """Manager for all scalable storage components"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.document_storage: Optional[DocumentStorage] = None
        self.database_storage: Optional[DatabaseStorage] = None
        self.cloud_logging_handler: Optional[CloudLoggingHandler] = None
        
        self._setup_storage()
    
    def _setup_storage(self):
        """Setup storage components based on configuration"""
        # Setup document storage (optional)
        if self.config.get('AWS_ACCESS_KEY_ID') and AWS_AVAILABLE:
            try:
                self.document_storage = S3DocumentStorage(
                    access_key=self.config['AWS_ACCESS_KEY_ID'],
                    secret_key=self.config['AWS_SECRET_ACCESS_KEY'],
                    region=self.config.get('AWS_REGION', 'us-east-1'),
                    bucket_name=self.config.get('S3_BUCKET_NAME', 'raganything-documents'),
                    endpoint_url=self.config.get('S3_ENDPOINT_URL')
                )
            except Exception as e:
                logging.warning(f"Failed to setup S3 storage: {e}")
        elif self.config.get('MINIO_ENDPOINT') and MINIO_AVAILABLE:
            try:
                self.document_storage = MinIODocumentStorage(
                    endpoint=self.config['MINIO_ENDPOINT'],
                    access_key=self.config['MINIO_ACCESS_KEY'],
                    secret_key=self.config['MINIO_SECRET_KEY'],
                    bucket_name=self.config.get('MINIO_BUCKET_NAME', 'raganything-documents'),
                    secure=self.config.get('MINIO_SECURE', True)
                )
            except Exception as e:
                logging.warning(f"Failed to setup MinIO storage: {e}")
        
        # Setup database storage (MongoDB is preferred, PostgreSQL is optional)
        if self.config.get('MONGO_URI'):
            try:
                self.database_storage = DatabaseStorage(
                    db_type="mongodb",
                    uri=self.config['MONGO_URI'],
                    database=self.config.get('MONGO_DATABASE', 'raganything')
                )
            except Exception as e:
                logging.error(f"Failed to setup MongoDB storage: {e}")
                raise
        elif self.config.get('POSTGRES_HOST') and POSTGRES_AVAILABLE:
            try:
                self.database_storage = DatabaseStorage(
                    db_type="postgresql",
                    host=self.config['POSTGRES_HOST'],
                    port=self.config.get('POSTGRES_PORT', 5432),
                    user=self.config['POSTGRES_USER'],
                    password=self.config['POSTGRES_PASSWORD'],
                    database=self.config['POSTGRES_DATABASE']
                )
            except Exception as e:
                logging.warning(f"Failed to setup PostgreSQL storage: {e}")
        else:
            # MongoDB is required for scalable storage
            raise ValueError("MongoDB is required for scalable storage. Set MONGO_URI environment variable.")
        
        # Setup cloud logging
        if self.config.get('ELASTICSEARCH_URL'):
            self.cloud_logging_handler = CloudLoggingHandler(
                storage_type="elasticsearch",
                url=self.config['ELASTICSEARCH_URL']
            )
        elif self.config.get('REDIS_URI'):
            self.cloud_logging_handler = CloudLoggingHandler(
                storage_type="redis",
                url=self.config['REDIS_URI']
            )
    
    async def upload_document(self, file_path: str, doc_id: str, metadata: Optional[Dict[str, Any]] = None) -> str:
        """Upload document to scalable storage"""
        if not self.document_storage:
            # Fallback to local storage
            return file_path
        
        key = f"documents/{doc_id}/{Path(file_path).name}"
        storage_url = await self.document_storage.upload_file(file_path, key, metadata)
        
        # Store metadata in database
        if self.database_storage and metadata:
            await self.database_storage.store_document_metadata(doc_id, {
                **metadata,
                'storage_url': storage_url,
                'original_path': file_path,
                'storage_key': key
            })
        
        return storage_url
    
    async def download_document(self, doc_id: str, local_path: str) -> str:
        """Download document from scalable storage"""
        if not self.document_storage:
            # Fallback to local storage
            return local_path
        
        # Get metadata to find storage key
        metadata = await self.database_storage.get_document_metadata(doc_id) if self.database_storage else None
        if not metadata or 'storage_key' not in metadata:
            raise Exception(f"No storage metadata found for document: {doc_id}")
        
        return await self.document_storage.download_file(metadata['storage_key'], local_path)
    
    def setup_cloud_logging(self, logger: logging.Logger):
        """Setup cloud logging for a logger"""
        if self.cloud_logging_handler:
            logger.addHandler(self.cloud_logging_handler)
            logger.info("Cloud logging enabled")


def create_storage_manager() -> ScalableStorageManager:
    """Create storage manager from environment variables"""
    config = {
        # AWS S3
        'AWS_ACCESS_KEY_ID': os.getenv('AWS_ACCESS_KEY_ID'),
        'AWS_SECRET_ACCESS_KEY': os.getenv('AWS_SECRET_ACCESS_KEY'),
        'AWS_REGION': os.getenv('AWS_REGION'),
        'S3_BUCKET_NAME': os.getenv('S3_BUCKET_NAME'),
        'S3_ENDPOINT_URL': os.getenv('S3_ENDPOINT_URL'),
        
        # MinIO
        'MINIO_ENDPOINT': os.getenv('MINIO_ENDPOINT'),
        'MINIO_ACCESS_KEY': os.getenv('MINIO_ACCESS_KEY'),
        'MINIO_SECRET_KEY': os.getenv('MINIO_SECRET_KEY'),
        'MINIO_BUCKET_NAME': os.getenv('MINIO_BUCKET_NAME'),
        'MINIO_SECURE': os.getenv('MINIO_SECURE', 'true').lower() == 'true',
        
        # PostgreSQL
        'POSTGRES_HOST': os.getenv('POSTGRES_HOST'),
        'POSTGRES_PORT': os.getenv('POSTGRES_PORT'),
        'POSTGRES_USER': os.getenv('POSTGRES_USER'),
        'POSTGRES_PASSWORD': os.getenv('POSTGRES_PASSWORD'),
        'POSTGRES_DATABASE': os.getenv('POSTGRES_DATABASE'),
        
        # MongoDB
        'MONGO_URI': os.getenv('MONGO_URI'),
        'MONGO_DATABASE': os.getenv('MONGO_DATABASE'),
        
        # Logging
        'ELASTICSEARCH_URL': os.getenv('ELASTICSEARCH_URL'),
        'REDIS_URI': os.getenv('REDIS_URI'),
    }
    
    return ScalableStorageManager(config)
