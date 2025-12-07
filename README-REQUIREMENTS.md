# 📦 RAG-Anything Requirements Guide

## 🎯 **Updated Requirements Structure**

I've updated the requirements to make S3/MinIO **optional** and use **MongoDB** as the primary metadata storage, while keeping Redis for caching.

---

## 📋 **Requirements Files**

### **1. `requirements.txt` - Main Requirements**
```bash
# Core RAG-Anything dependencies (REQUIRED)
huggingface_hub
lightrag-hku
mineru[core]
tqdm

# Scalable Storage Dependencies (REQUIRED for scalable features)
pymongo>=4.3.0                   # MongoDB for metadata storage
redis>=4.5.0                     # Redis for caching

# Optional Document Storage (install only if needed)
# Uncomment the storage provider you want to use:

# AWS S3 (uncomment if using AWS S3)
# boto3>=1.26.0

# MinIO (uncomment if using MinIO)
# minio>=7.1.0
```

### **2. `requirements-core.txt` - Minimal Requirements**
```bash
# Core RAG-Anything dependencies (REQUIRED)
huggingface_hub
lightrag-hku
mineru[core]
tqdm

# Scalable Storage Dependencies (REQUIRED for scalable features)
pymongo>=4.3.0                   # MongoDB for metadata storage
redis>=4.5.0                     # Redis for caching
```

### **3. `requirements-scalable.txt` - Full Scalable Requirements**
```bash
# All dependencies including optional ones
# Use this if you want all features
```

---

## 🚀 **Installation Options**

### **Option 1: Core Installation (Recommended)**
```bash
# Install only required dependencies
pip install -r requirements-core.txt

# Or install directly
pip install huggingface_hub lightrag-hku mineru[core] tqdm pymongo redis
```

### **Option 2: Main Installation**
```bash
# Install main requirements (includes optional but commented)
pip install -r requirements.txt
```

### **Option 3: Add Optional Storage (if needed)**
```bash
# Install core first
pip install -r requirements-core.txt

# Then add optional storage providers as needed:

# For AWS S3
pip install boto3

# For MinIO
pip install minio

# For Google Cloud Storage
pip install google-cloud-storage

# For Azure Blob Storage
pip install azure-storage-blob
```

---

## 🏗️ **Architecture Overview**

### **Required Components:**
- ✅ **MongoDB** - Metadata storage (required for scalable features)
- ✅ **Redis** - Caching (required for performance)
- ✅ **Qdrant** - Vector storage (required for embeddings)
- ✅ **Neo4j** - Graph storage (your existing setup)

### **Optional Components:**
- 🔧 **S3/MinIO** - Document storage (optional, falls back to local)
- 🔧 **PostgreSQL** - Alternative to MongoDB (optional)
- 🔧 **Elasticsearch** - Cloud logging (optional)
- 🔧 **Prometheus/Grafana** - Monitoring (optional)

---

## 📊 **Storage Configuration**

### **Required Environment Variables:**
```bash
# MongoDB (REQUIRED)
MONGO_URI=mongodb://localhost:27017/
MONGO_DATABASE=raganything_dev

# Redis (REQUIRED)
REDIS_URI=redis://localhost:6379

# Neo4j (REQUIRED - your existing setup)
NEO4J_URI=neo4j+s://0a62447c.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=dhJxXR0t-PH8mnZLlC4VsWUduCHJ58eCODuttMFLxbg
NEO4J_DATABASE=neo4j

# Qdrant (REQUIRED)
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=dev-qdrant-key
```

### **Optional Environment Variables:**
```bash
# AWS S3 (OPTIONAL)
# AWS_ACCESS_KEY_ID=your-aws-access-key
# AWS_SECRET_ACCESS_KEY=your-aws-secret-key
# S3_BUCKET_NAME=raganything-documents

# MinIO (OPTIONAL)
# MINIO_ENDPOINT=http://localhost:9000
# MINIO_ACCESS_KEY=minioadmin
# MINIO_SECRET_KEY=minioadmin
# MINIO_BUCKET_NAME=raganything-documents

# PostgreSQL (OPTIONAL - alternative to MongoDB)
# POSTGRES_HOST=localhost
# POSTGRES_USER=raganything
# POSTGRES_PASSWORD=password
# POSTGRES_DATABASE=raganything
```

---

## 🔧 **Quick Setup**

### **1. Install Core Dependencies:**
```bash
pip install -r requirements-core.txt
```

### **2. Set Up Required Services:**
```bash
# Start MongoDB and Redis
docker run -d --name mongodb -p 27017:27017 mongo:7.0
docker run -d --name redis -p 6379:6379 redis:7-alpine

# Or use the scalable setup script
./scripts/setup-dev-scalable.sh
```

### **3. Configure Environment:**
```bash
# Copy the scalable environment file
cp env.dev.scalable .env

# Edit .env with your MongoDB and Redis settings
```

### **4. Run RAG-Anything:**
```python
from raganything import RAGAnything

# Automatically uses MongoDB for metadata and Redis for caching
rag = RAGAnything()
await rag.process_document_complete("document.pdf")
```

---

## 🎯 **Benefits of This Approach**

### **✅ Advantages:**
- **Minimal dependencies** - Only install what you need
- **MongoDB focus** - Simple, scalable metadata storage
- **Optional cloud storage** - Add S3/MinIO only if needed
- **Graceful fallback** - Works with local storage if cloud not available
- **Easy scaling** - Add more services as needed

### **📊 Storage Flow:**
```
Documents → Local Storage (default) or Cloud Storage (optional)
Metadata → MongoDB (required)
Cache → Redis (required)
Vectors → Qdrant (required)
Graph → Neo4j (required)
Logs → Local (default) or Cloud (optional)
```

---

## 🚀 **Scaling Path**

### **Phase 1: Core Setup**
```bash
# Install core dependencies
pip install -r requirements-core.txt

# Set up MongoDB + Redis
# Process documents with local storage
```

### **Phase 2: Add Cloud Storage (Optional)**
```bash
# Install cloud storage provider
pip install boto3  # or minio

# Configure environment variables
# Documents now stored in cloud
```

### **Phase 3: Add Monitoring (Optional)**
```bash
# Install monitoring tools
pip install elasticsearch prometheus-client

# Set up ELK stack
# Professional logging and monitoring
```

---

## 💰 **Cost Optimization**

### **Minimal Setup (Free):**
- MongoDB (self-hosted)
- Redis (self-hosted)
- Local document storage
- **Cost: $0**

### **Cloud Setup (Paid):**
- MongoDB Atlas: $9/month
- Redis Cloud: $5/month
- AWS S3: $0.023/GB/month
- **Cost: ~$15-50/month**

---

## 🎉 **Summary**

### **What's Required:**
- ✅ **Core RAG-Anything** (huggingface_hub, lightrag-hku, mineru, tqdm)
- ✅ **MongoDB** (pymongo) - for metadata storage
- ✅ **Redis** (redis) - for caching

### **What's Optional:**
- 🔧 **S3/MinIO** (boto3/minio) - for cloud document storage
- 🔧 **PostgreSQL** (psycopg2) - alternative to MongoDB
- 🔧 **Elasticsearch** (elasticsearch) - for cloud logging
- 🔧 **Monitoring** (prometheus-client, etc.) - for observability

### **Installation:**
```bash
# Minimal installation
pip install -r requirements-core.txt

# Add optional features as needed
pip install boto3  # for S3
pip install minio  # for MinIO
```

**Perfect for your use case: MongoDB for metadata, optional cloud storage, minimal dependencies!** 🚀
