"""
Scalable Storage Example for RAG-Anything

This example demonstrates how to use RAG-Anything with scalable storage:
- Document storage (S3, MinIO, GCS, Azure)
- Cloud logging (ELK Stack, Cloud Logging)
- Database storage (PostgreSQL, MongoDB)
"""

import asyncio
import os
from pathlib import Path
from raganything import RAGAnything

# Set up environment variables for scalable storage
os.environ.update({
    # MinIO Configuration (for development)
    'MINIO_ENDPOINT': 'http://localhost:9000',
    'MINIO_ACCESS_KEY': 'minioadmin',
    'MINIO_SECRET_KEY': 'minioadmin',
    'MINIO_BUCKET_NAME': 'raganything-dev-documents',
    'MINIO_SECURE': 'false',
    
    # PostgreSQL Configuration
    'POSTGRES_HOST': 'localhost',
    'POSTGRES_PORT': '5432',
    'POSTGRES_USER': 'raganything_dev',
    'POSTGRES_PASSWORD': 'dev_password',
    'POSTGRES_DATABASE': 'raganything_dev',
    
    # Elasticsearch Configuration
    'ELASTICSEARCH_URL': 'http://localhost:9200',
    
    # Neo4j Configuration (your existing setup)
    'NEO4J_URI': 'neo4j+s://0a62447c.databases.neo4j.io',
    'NEO4J_USERNAME': 'neo4j',
    'NEO4J_PASSWORD': 'dhJxXR0t-PH8mnZLlC4VsWUduCHJ58eCODuttMFLxbg',
    'NEO4J_DATABASE': 'neo4j',
    'AURA_INSTANCEID': '0a62447c',
    'AURA_INSTANCENAME': 'Free instance',
    
    # Ollama Configuration
    'LLM_BINDING': 'ollama',
    'LLM_MODEL': 'llama3.1:latest',
    'LLM_BINDING_HOST': 'http://localhost:11434',
    'EMBEDDING_BINDING': 'ollama',
    'EMBEDDING_MODEL': 'bge-m3:latest',
    'EMBEDDING_BINDING_HOST': 'http://localhost:11434',
    
    # Qdrant Configuration
    'QDRANT_URL': 'http://localhost:6333',
    'QDRANT_API_KEY': 'dev-qdrant-key',
    
    # Redis Configuration
    'REDIS_URI': 'redis://localhost:6379',
})


async def demonstrate_scalable_storage():
    """Demonstrate scalable storage functionality"""
    
    print("🚀 Initializing RAG-Anything with Scalable Storage...")
    
    # Initialize RAG-Anything with scalable storage
    rag = RAGAnything()
    
    print("✅ RAG-Anything initialized with scalable storage")
    print(f"📊 Storage Manager: {rag.storage_manager is not None}")
    
    if rag.storage_manager:
        print(f"📄 Document Storage: {rag.storage_manager.document_storage is not None}")
        print(f"🗄️ Database Storage: {rag.storage_manager.database_storage is not None}")
        print(f"📊 Cloud Logging: {rag.storage_manager.cloud_logging_handler is not None}")
    
    # Example document path
    document_path = "examples/sample_document.pdf"
    
    if not os.path.exists(document_path):
        print(f"❌ Sample document not found: {document_path}")
        print("Please create a sample document to test with")
        return
    
    print(f"\n📄 Processing document: {document_path}")
    
    # Generate a unique document ID
    doc_id = f"doc_{Path(document_path).stem}_{int(asyncio.get_event_loop().time())}"
    
    try:
        # Upload document to scalable storage
        print("⬆️ Uploading document to scalable storage...")
        storage_url = await rag.upload_document_to_storage(
            file_path=document_path,
            doc_id=doc_id,
            metadata={
                'title': 'Sample Document',
                'author': 'RAG-Anything Example',
                'description': 'Demonstration of scalable storage'
            }
        )
        print(f"✅ Document uploaded: {storage_url}")
        
        # Process the document
        print("🔄 Processing document...")
        result = await rag.process_document_complete(document_path)
        print(f"✅ Document processed successfully")
        print(f"📊 Processing result: {result}")
        
        # Query the processed document
        print("\n❓ Querying the processed document...")
        query = "What is this document about?"
        response = await rag.aquery(query)
        print(f"🤖 Query: {query}")
        print(f"📝 Response: {response}")
        
        # Test document download
        print("\n⬇️ Testing document download...")
        download_path = f"/tmp/downloaded_{doc_id}.pdf"
        downloaded_path = await rag.download_document_from_storage(doc_id, download_path)
        print(f"✅ Document downloaded: {downloaded_path}")
        
        # Clean up downloaded file
        if os.path.exists(downloaded_path):
            os.remove(downloaded_path)
            print("🧹 Cleaned up downloaded file")
        
    except Exception as e:
        print(f"❌ Error during processing: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Clean up resources
        print("\n🧹 Cleaning up resources...")
        await rag.finalize_storages()
        print("✅ Cleanup complete")


async def demonstrate_cloud_logging():
    """Demonstrate cloud logging functionality"""
    
    print("\n📊 Testing Cloud Logging...")
    
    # Initialize RAG-Anything
    rag = RAGAnything()
    
    # Test logging at different levels
    rag.logger.info("This is an info message from RAG-Anything")
    rag.logger.warning("This is a warning message from RAG-Anything")
    rag.logger.error("This is an error message from RAG-Anything")
    rag.logger.debug("This is a debug message from RAG-Anything")
    
    print("✅ Cloud logging test complete")
    print("📊 Check your Elasticsearch/Kibana for the logs")


async def demonstrate_database_storage():
    """Demonstrate database storage functionality"""
    
    print("\n🗄️ Testing Database Storage...")
    
    # Initialize RAG-Anything
    rag = RAGAnything()
    
    if rag.storage_manager and rag.storage_manager.database_storage:
        # Test storing document metadata
        doc_id = "test_doc_123"
        metadata = {
            'title': 'Test Document',
            'author': 'Test Author',
            'file_size': 1024,
            'upload_time': '2024-01-01T00:00:00Z'
        }
        
        # Store metadata
        success = await rag.storage_manager.database_storage.store_document_metadata(doc_id, metadata)
        print(f"✅ Metadata stored: {success}")
        
        # Retrieve metadata
        retrieved_metadata = await rag.storage_manager.database_storage.get_document_metadata(doc_id)
        print(f"📊 Retrieved metadata: {retrieved_metadata}")
        
    else:
        print("❌ Database storage not available")


def demonstrate_configuration():
    """Demonstrate configuration options"""
    
    print("\n⚙️ Configuration Options:")
    print("=" * 50)
    
    # Show current configuration
    rag = RAGAnything()
    config_info = rag.get_config_info()
    
    print("📁 Directory Configuration:")
    for key, value in config_info.get('directory', {}).items():
        print(f"  {key}: {value}")
    
    print("\n🔧 Parsing Configuration:")
    for key, value in config_info.get('parsing', {}).items():
        print(f"  {key}: {value}")
    
    print("\n🎯 Multimodal Configuration:")
    for key, value in config_info.get('multimodal', {}).items():
        print(f"  {key}: {value}")
    
    print("\n📊 Batch Configuration:")
    for key, value in config_info.get('batch', {}).items():
        print(f"  {key}: {value}")


async def main():
    """Main demonstration function"""
    
    print("🚀 RAG-Anything Scalable Storage Demonstration")
    print("=" * 60)
    
    # Show configuration
    demonstrate_configuration()
    
    # Test cloud logging
    await demonstrate_cloud_logging()
    
    # Test database storage
    await demonstrate_database_storage()
    
    # Test document processing with scalable storage
    await demonstrate_scalable_storage()
    
    print("\n🎉 Demonstration complete!")
    print("\n📋 Next Steps:")
    print("1. Set up your storage providers (MinIO, PostgreSQL, Elasticsearch)")
    print("2. Configure your environment variables")
    print("3. Run the scalable setup scripts")
    print("4. Start processing your documents with unlimited storage!")


if __name__ == "__main__":
    asyncio.run(main())
