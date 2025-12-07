# 🚀 RAG-Anything Environment Configurations

This project includes separate configurations for **Development** and **Production** environments, using the same services but with different scales and optimizations.

## 📋 Environment Overview

| Aspect | Development | Production |
|--------|-------------|------------|
| **Purpose** | Local development & testing | High-performance production |
| **Scale** | Small (1-10 documents) | Large (500+ books) |
| **Resources** | Minimal (2-4GB RAM) | High (8-16GB RAM) |
| **Performance** | Basic | Optimized |
| **Security** | Basic | Full security |
| **Monitoring** | Debug logging | Production logging |

## 🛠️ Services Used (Both Environments)

### Core Services
- **RAG-Anything**: Main application
- **Ollama**: LLM and embedding service
- **Qdrant**: Vector database for embeddings
- **Redis**: Caching and session storage
- **Neo4j**: Knowledge graph storage (your existing setup)

### Additional Production Services
- **Nginx**: Load balancer and SSL termination
- **SSL**: HTTPS encryption

## 🔧 Quick Setup

### Development Environment
```bash
# Setup development environment
./scripts/setup-dev.sh

# Or manually:
cp env.dev .env
docker-compose -f docker-compose.dev.yml up -d
```

### Production Environment
```bash
# Setup production environment
./scripts/setup-prod.sh

# Or manually:
cp env.prod .env
docker-compose -f docker-compose.prod.yml up -d
```

## 📊 Configuration Comparison

### Performance Settings

| Setting | Development | Production |
|---------|-------------|------------|
| `MAX_CONCURRENT_FILES` | 2 | 8 |
| `MAX_ASYNC` | 4 | 16 |
| `EMBEDDING_FUNC_MAX_ASYNC` | 8 | 32 |
| `EMBEDDING_BATCH_NUM` | 32 | 128 |
| `TOP_K` | 50 | 200 |
| `MAX_GRAPH_NODES` | 1000 | 10000 |

### Resource Limits

| Service | Development | Production |
|---------|-------------|------------|
| **RAG-Anything** | 2GB RAM, 1 CPU | 8GB RAM, 4 CPU |
| **Ollama** | 2GB RAM, 1 CPU | 4GB RAM, 2 CPU |
| **Qdrant** | 1GB RAM, 0.5 CPU | 4GB RAM, 2 CPU |
| **Redis** | 512MB RAM, 0.25 CPU | 2GB RAM, 1 CPU |

### WEBUI Configuration

| Setting | Development | Production |
|---------|-------------|------------|
| `HOST` | 0.0.0.0 | 0.0.0.0 |
| `PORT` | 9621 | 9621 |
| `WEBUI_TITLE` | 'RAG-Anything Development' | 'RAG-Anything Production' |
| `WEBUI_DESCRIPTION` | "Development RAG System" | "Production RAG System" |
| `WORKERS` | 1 | 4 |
| `CORS_ORIGINS` | localhost:3000,8080,9621 | yourdomain.com, localhost |
| `SSL` | false | true |

### Logging & Monitoring

| Setting | Development | Production |
|---------|-------------|------------|
| `LOG_LEVEL` | DEBUG | INFO |
| `VERBOSE` | true | false |
| `LOG_MAX_BYTES` | 10MB | 100MB |
| `LOG_BACKUP_COUNT` | 3 | 10 |

## 🚀 Usage Examples

### Development Workflow
```bash
# 1. Start development environment
./scripts/setup-dev.sh

# 2. Upload test documents
cp test_document.pdf documents/

# 3. Process document
curl -X POST http://localhost:9621/upload -F "file=@documents/test_document.pdf"

# 4. Query document
curl -X POST http://localhost:9621/query -d '{"query": "What is this document about?"}'

# 5. View logs
docker-compose -f docker-compose.dev.yml logs -f raganything-dev

# 6. Stop environment
docker-compose -f docker-compose.dev.yml down
```

### Production Workflow
```bash
# 1. Start production environment
./scripts/setup-prod.sh

# 2. Upload large document collection
rsync -av large_document_collection/ documents/

# 3. Process documents in batch
curl -X POST https://localhost/api/batch-process -d '{"folder": "documents/"}'

# 4. Monitor processing
curl -X GET https://localhost/api/processing-status

# 5. Query with high performance
curl -X POST https://localhost/api/query -d '{"query": "Find information about..."}'

# 6. Scale services
docker-compose -f docker-compose.prod.yml up -d --scale raganything-prod=3
```

## 🔍 Service URLs

### Development
- **RAG-Anything WebUI**: http://localhost:9621
- **RAG-Anything API**: http://localhost:9621/api
- **Ollama**: http://localhost:11434
- **Qdrant**: http://localhost:6333
- **Redis**: localhost:6379

### Production
- **RAG-Anything WebUI**: https://localhost (SSL)
- **RAG-Anything API**: https://localhost/api (SSL)
- **RAG-Anything (Direct)**: http://localhost:9621
- **Ollama**: http://localhost:11434
- **Qdrant**: http://localhost:6333
- **Redis**: localhost:6379

## 📁 Directory Structure

```
RAG-Anything/
├── env.dev                    # Development environment config
├── env.prod                   # Production environment config
├── docker-compose.dev.yml     # Development Docker Compose
├── docker-compose.prod.yml    # Production Docker Compose
├── scripts/
│   ├── setup-dev.sh          # Development setup script
│   └── setup-prod.sh         # Production setup script
├── rag_storage_dev/          # Development RAG storage
├── rag_storage/              # Production RAG storage
├── output_dev/               # Development parsed documents
├── output/                   # Production parsed documents
├── logs_dev/                 # Development logs
├── logs/                     # Production logs
└── documents/                # Upload documents here
```

## 🔧 Environment Switching

### Switch to Development
```bash
# Stop current environment
docker-compose down

# Switch to development
cp env.dev .env
docker-compose -f docker-compose.dev.yml up -d
```

### Switch to Production
```bash
# Stop current environment
docker-compose down

# Switch to production
cp env.prod .env
docker-compose -f docker-compose.prod.yml up -d
```

## 🚨 Important Notes

### Development Environment
- ✅ **Use for**: Testing, development, small document collections
- ✅ **Resources**: Minimal (2-4GB RAM total)
- ✅ **Performance**: Basic (good for testing)
- ❌ **Not suitable for**: Large document collections, multiple users

### Production Environment
- ✅ **Use for**: Large document collections (500+ books)
- ✅ **Resources**: High (8-16GB RAM total)
- ✅ **Performance**: Optimized for scale
- ✅ **Security**: Full SSL, authentication, API keys
- ✅ **Monitoring**: Production logging and monitoring

## 🔧 Customization

### Modify Development Settings
Edit `env.dev` to adjust development-specific settings:
```bash
# Example: Increase development concurrency
MAX_CONCURRENT_FILES=4
MAX_ASYNC=8
```

### Modify Production Settings
Edit `env.prod` to adjust production-specific settings:
```bash
# Example: Increase production scale
MAX_CONCURRENT_FILES=12
MAX_ASYNC=24
```

## 📊 Performance Monitoring

### Development Monitoring
```bash
# View resource usage
docker stats

# View logs
docker-compose -f docker-compose.dev.yml logs -f

# Check service health
curl http://localhost:9621/health
```

### Production Monitoring
```bash
# View resource usage
docker stats

# View logs
docker-compose -f docker-compose.prod.yml logs -f

# Check service health
curl https://localhost/health

# Monitor Redis
redis-cli -h localhost -p 6379 info memory

# Monitor Qdrant
curl http://localhost:6333/collections
```

## 🆘 Troubleshooting

### Common Issues

#### Development Environment
```bash
# Service not starting
docker-compose -f docker-compose.dev.yml logs [service-name]

# Out of memory
# Reduce MAX_CONCURRENT_FILES and MAX_ASYNC in env.dev

# Port conflicts
# Change ports in docker-compose.dev.yml
```

#### Production Environment
```bash
# SSL certificate issues
# Regenerate certificates: ./scripts/setup-prod.sh

# High memory usage
# Monitor with: docker stats
# Scale down if needed

# Performance issues
# Check logs: docker-compose -f docker-compose.prod.yml logs -f
# Monitor Redis and Qdrant performance
```

## 🎯 Best Practices

### Development
- Use development environment for testing and development
- Keep document collections small (< 10 documents)
- Use debug logging for troubleshooting
- Test new features in development first

### Production
- Use production environment for large-scale deployments
- Monitor resource usage regularly
- Use SSL for security
- Implement proper backup strategies
- Scale services based on load

---

**Ready to get started?** Choose your environment and run the appropriate setup script! 🚀
