# 🚀 RAG-Anything Scalable Architecture

This document describes the **scalable architecture** for RAG-Anything that uses external storage solutions instead of storing everything on the same server.

## 🎯 Why Scalable Architecture?

### **Problems with Single-Server Storage:**
- ❌ **Limited disk space** for large document collections
- ❌ **No redundancy** - single point of failure
- ❌ **Poor performance** with large files
- ❌ **Difficult to scale** horizontally
- ❌ **Log management** becomes complex
- ❌ **Backup and recovery** challenges

### **Benefits of Scalable Architecture:**
- ✅ **Unlimited storage** with cloud providers
- ✅ **High availability** with redundancy
- ✅ **Better performance** with distributed storage
- ✅ **Easy horizontal scaling**
- ✅ **Centralized logging** and monitoring
- ✅ **Automated backups** and disaster recovery

---

## 🏗️ Scalable Architecture Overview

### **Storage Layer Separation:**

| Component | Local Storage | Scalable Storage |
|-----------|---------------|------------------|
| **Documents** | ❌ Local files | ✅ S3/MinIO/GCS/Azure |
| **Logs** | ❌ Local files | ✅ ELK Stack/Cloud Logging |
| **Metrics** | ❌ Local files | ✅ Prometheus/Grafana |
| **Application Data** | ❌ Local files | ✅ PostgreSQL/MongoDB |
| **Cache** | ✅ Redis | ✅ Redis Cluster |
| **Vectors** | ✅ Qdrant | ✅ Qdrant Cluster |
| **Graph** | ✅ Neo4j | ✅ Neo4j Aura (your setup) |

---

## 📊 Storage Solutions

### **1. Document Storage (Binary Files)**

#### **AWS S3** (Recommended for Production)
```bash
# Configuration
AWS_ACCESS_KEY_ID=your-aws-access-key
AWS_SECRET_ACCESS_KEY=your-aws-secret-key
AWS_REGION=us-east-1
S3_BUCKET_NAME=raganything-prod-documents
S3_ENDPOINT_URL=https://s3.amazonaws.com
```

#### **MinIO** (Self-hosted S3-compatible)
```bash
# Configuration
MINIO_ENDPOINT=http://localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=raganything-dev-documents
```

#### **Google Cloud Storage**
```bash
# Configuration
GCS_BUCKET_NAME=raganything-prod-documents
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
```

#### **Azure Blob Storage**
```bash
# Configuration
AZURE_STORAGE_ACCOUNT_NAME=raganythingprod
AZURE_STORAGE_ACCOUNT_KEY=your-azure-storage-key
AZURE_CONTAINER_NAME=documents
```

### **2. Logging Solutions**

#### **ELK Stack** (Elasticsearch, Logstash, Kibana)
```bash
# Configuration
ELASTICSEARCH_URL=http://localhost:9200
LOGSTASH_URL=http://localhost:5044
KIBANA_URL=http://localhost:5601
```

#### **Cloud Logging Services**
```bash
# AWS CloudWatch
AWS_CLOUDWATCH_LOG_GROUP=raganything-prod-logs
AWS_CLOUDWATCH_LOG_STREAM=raganything-app

# Google Cloud Logging
GOOGLE_CLOUD_PROJECT_ID=your-project-id
GOOGLE_CLOUD_LOG_NAME=raganything-prod

# Azure Monitor
AZURE_LOG_ANALYTICS_WORKSPACE_ID=your-workspace-id
```

### **3. Monitoring Solutions**

#### **Prometheus + Grafana**
```bash
# Configuration
PROMETHEUS_URL=http://localhost:9090
GRAFANA_URL=http://localhost:3000
```

#### **APM Solutions**
```bash
# New Relic
NEW_RELIC_LICENSE_KEY=your-newrelic-license-key

# DataDog
DD_API_KEY=your-datadog-api-key
DD_SERVICE=raganything-prod
```

### **4. Application Data Storage**

#### **PostgreSQL** (Relational Data)
```bash
# Configuration
POSTGRES_HOST=postgres-cluster.yourdomain.com
POSTGRES_PORT=5432
POSTGRES_USER=raganything_prod
POSTGRES_PASSWORD=secure_prod_password
POSTGRES_DATABASE=raganything_prod
```

#### **MongoDB** (Document Metadata)
```bash
# Configuration
MONGO_URI=mongodb://raganything_prod:secure_prod_password@mongo-cluster.yourdomain.com:27017/raganything_prod
MONGO_DATABASE=raganything_prod
```

---

## 🚀 Quick Setup

### **Development (Scalable)**
```bash
# Setup development environment with external storage
./scripts/setup-dev-scalable.sh

# Or manually:
cp env.dev.scalable .env
docker-compose -f docker-compose.dev.scalable.yml up -d
```

### **Production (Scalable)**
```bash
# Setup production environment with external storage
./scripts/setup-prod-scalable.sh

# Or manually:
cp env.prod.scalable .env
docker-compose -f docker-compose.prod.scalable.yml up -d
```

---

## 📋 Service URLs (Scalable)

### **Development (Scalable)**
- **RAG-Anything**: http://localhost:9621
- **MinIO**: http://localhost:9000 (admin/minioadmin)
- **MinIO Console**: http://localhost:9001
- **Elasticsearch**: http://localhost:9200
- **Kibana**: http://localhost:5601
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **PostgreSQL**: localhost:5432

### **Production (Scalable)**
- **RAG-Anything**: https://localhost (SSL)
- **MinIO**: https://minio.yourdomain.com
- **Elasticsearch**: https://elasticsearch.yourdomain.com:9200
- **Kibana**: https://kibana.yourdomain.com:5601
- **Prometheus**: https://prometheus.yourdomain.com:9090
- **Grafana**: https://grafana.yourdomain.com:3000

---

## 🔧 Configuration Files

### **Environment Files**
- `env.dev.scalable` - Development with external storage
- `env.prod.scalable` - Production with external storage

### **Docker Compose Files**
- `docker-compose.dev.scalable.yml` - Development services
- `docker-compose.prod.scalable.yml` - Production services

### **Setup Scripts**
- `scripts/setup-dev-scalable.sh` - Development setup
- `scripts/setup-prod-scalable.sh` - Production setup

---

## 📊 Resource Requirements

### **Development (Scalable)**
| Service | Memory | CPU | Storage |
|---------|--------|-----|---------|
| RAG-Anything | 2GB | 1 CPU | External |
| MinIO | 512MB | 0.25 CPU | External |
| Elasticsearch | 1GB | 0.5 CPU | External |
| PostgreSQL | 512MB | 0.25 CPU | External |
| Prometheus | 512MB | 0.25 CPU | External |
| Grafana | 512MB | 0.25 CPU | External |
| **Total** | **5GB** | **2.5 CPU** | **External** |

### **Production (Scalable)**
| Service | Memory | CPU | Storage |
|---------|--------|-----|---------|
| RAG-Anything | 8GB | 4 CPU | External |
| MinIO | 2GB | 1 CPU | External |
| Elasticsearch | 2GB | 1 CPU | External |
| PostgreSQL | 2GB | 1 CPU | External |
| Prometheus | 1GB | 0.5 CPU | External |
| Grafana | 1GB | 0.5 CPU | External |
| **Total** | **16GB** | **8 CPU** | **External** |

---

## 🔄 Data Flow

### **Document Processing Flow:**
1. **Upload** → MinIO/S3 (binary storage)
2. **Parse** → RAG-Anything (processing)
3. **Embed** → Qdrant (vector storage)
4. **Graph** → Neo4j (knowledge graph)
5. **Metadata** → PostgreSQL (application data)
6. **Logs** → Elasticsearch (logging)
7. **Metrics** → Prometheus (monitoring)

### **Query Flow:**
1. **Query** → RAG-Anything (API)
2. **Vector Search** → Qdrant (similarity search)
3. **Graph Traversal** → Neo4j (knowledge graph)
4. **Cache Check** → Redis (caching)
5. **Response** → Client (result)

---

## 🚀 Scaling Strategies

### **Horizontal Scaling**
```bash
# Scale RAG-Anything instances
docker-compose -f docker-compose.prod.scalable.yml up -d --scale raganything-prod-scalable=3

# Scale with load balancer
nginx -s reload
```

### **Storage Scaling**
```bash
# Add more MinIO nodes
docker-compose -f docker-compose.prod.scalable.yml up -d --scale minio-prod=3

# Use cloud storage (AWS S3, GCS, Azure)
# Update environment variables
```

### **Database Scaling**
```bash
# PostgreSQL read replicas
# MongoDB sharding
# Redis clustering
```

---

## 🔒 Security Considerations

### **Storage Security**
- ✅ **Encryption at rest** (S3, GCS, Azure)
- ✅ **Encryption in transit** (SSL/TLS)
- ✅ **Access control** (IAM, RBAC)
- ✅ **Audit logging** (CloudTrail, etc.)

### **Network Security**
- ✅ **VPC/Private networks**
- ✅ **Firewall rules**
- ✅ **SSL certificates**
- ✅ **API authentication**

---

## 💰 Cost Optimization

### **Storage Costs**
| Provider | Cost per GB/month | Best For |
|----------|-------------------|----------|
| **AWS S3** | $0.023 | Production |
| **Google Cloud** | $0.020 | Cost-effective |
| **Azure Blob** | $0.018 | Microsoft ecosystem |
| **MinIO** | $0.000 | Self-hosted |

### **Cost Optimization Tips**
- ✅ **Lifecycle policies** (move old data to cheaper storage)
- ✅ **Compression** (reduce storage costs)
- ✅ **Deduplication** (avoid duplicate storage)
- ✅ **Monitoring** (track usage and costs)

---

## 🆘 Troubleshooting

### **Common Issues**

#### **Storage Connection Issues**
```bash
# Check MinIO connection
curl http://localhost:9000/minio/health/live

# Check S3 credentials
aws s3 ls s3://your-bucket-name

# Check Elasticsearch
curl http://localhost:9200/_cluster/health
```

#### **Performance Issues**
```bash
# Check resource usage
docker stats

# Check storage performance
# Monitor I/O metrics in Grafana

# Check network latency
ping your-storage-endpoint
```

#### **Scaling Issues**
```bash
# Check service health
docker-compose -f docker-compose.prod.scalable.yml ps

# Check load balancer
nginx -t

# Check database connections
# Monitor connection pools
```

---

## 🎯 Migration Strategy

### **From Local to Scalable**

1. **Phase 1: Setup External Storage**
   ```bash
   # Setup MinIO/S3
   # Setup Elasticsearch
   # Setup PostgreSQL
   ```

2. **Phase 2: Migrate Data**
   ```bash
   # Migrate documents to S3
   # Migrate logs to Elasticsearch
   # Migrate metadata to PostgreSQL
   ```

3. **Phase 3: Update Configuration**
   ```bash
   # Update environment variables
   # Update application code
   # Test functionality
   ```

4. **Phase 4: Go Live**
   ```bash
   # Switch to scalable configuration
   # Monitor performance
   # Scale as needed
   ```

---

## 📈 Performance Expectations

### **With Scalable Architecture:**

| Metric | Local Storage | Scalable Storage |
|--------|---------------|------------------|
| **Document Upload** | 10-50 MB/s | 100-500 MB/s |
| **Query Response** | 100-500ms | 50-200ms |
| **Storage Capacity** | Limited | Unlimited |
| **Availability** | 99% | 99.9% |
| **Scalability** | Vertical only | Horizontal + Vertical |

---

## 🎉 Benefits Summary

### **Immediate Benefits:**
- ✅ **Unlimited storage** for documents
- ✅ **Centralized logging** and monitoring
- ✅ **Better performance** with distributed storage
- ✅ **Easy backup** and disaster recovery

### **Long-term Benefits:**
- ✅ **Horizontal scaling** capability
- ✅ **Cost optimization** with cloud storage
- ✅ **High availability** and redundancy
- ✅ **Professional monitoring** and alerting

---

**Ready to scale?** Choose your storage providers and run the scalable setup! 🚀
