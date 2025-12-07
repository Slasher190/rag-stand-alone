#!/bin/bash

# ========================================
# Development Environment Setup Script - Scalable
# ========================================

echo "🚀 Setting up RAG-Anything Development Environment (Scalable)..."

# Create development directories
echo "📁 Creating development directories..."
mkdir -p config
mkdir -p monitoring
mkdir -p documents

# Copy development environment file
echo "⚙️ Setting up development environment..."
cp env.dev.scalable .env

# Create Prometheus configuration
echo "📊 Creating Prometheus configuration..."
cat > monitoring/prometheus.yml << 'EOF'
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  # - "first_rules.yml"
  # - "second_rules.yml"

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'raganything'
    static_configs:
      - targets: ['raganything-dev-scalable:9621']
    metrics_path: '/metrics'
    scrape_interval: 5s

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-dev:6379']

  - job_name: 'qdrant'
    static_configs:
      - targets: ['qdrant-dev:6333']

  - job_name: 'elasticsearch'
    static_configs:
      - targets: ['elasticsearch-dev:9200']
EOF

# Start development services
echo "🐳 Starting development services..."
docker-compose -f docker-compose.dev.scalable.yml up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check service health
echo "🔍 Checking service health..."

# Check Ollama
if curl -s http://localhost:11434/api/tags > /dev/null; then
    echo "✅ Ollama is running"
else
    echo "❌ Ollama is not responding"
fi

# Check Qdrant
if curl -s http://localhost:6333/collections > /dev/null; then
    echo "✅ Qdrant is running"
else
    echo "❌ Qdrant is not responding"
fi

# Check Redis
if redis-cli -h localhost -p 6379 ping > /dev/null 2>&1; then
    echo "✅ Redis is running"
else
    echo "❌ Redis is not responding"
fi

# Check MongoDB
if mongosh --eval "db.runCommand('ping')" > /dev/null 2>&1; then
    echo "✅ MongoDB is running"
else
    echo "❌ MongoDB is not responding"
fi

# Check Elasticsearch
if curl -s http://localhost:9200/_cluster/health > /dev/null; then
    echo "✅ Elasticsearch is running"
else
    echo "❌ Elasticsearch is not responding"
fi

# Check PostgreSQL (optional)
if pg_isready -h localhost -p 5432 > /dev/null 2>&1; then
    echo "✅ PostgreSQL is running (optional)"
else
    echo "ℹ️ PostgreSQL is not running (optional)"
fi

# Check Prometheus
if curl -s http://localhost:9090/-/healthy > /dev/null; then
    echo "✅ Prometheus is running"
else
    echo "❌ Prometheus is not responding"
fi

# Check Grafana
if curl -s http://localhost:3000/api/health > /dev/null; then
    echo "✅ Grafana is running"
else
    echo "❌ Grafana is not responding"
fi

# Pull required Ollama models
echo "📥 Pulling required Ollama models..."
docker exec ollama-dev ollama pull llama3.1:latest
docker exec ollama-dev ollama pull bge-m3:latest

# Setup MongoDB database
echo "🗄️ Setting up MongoDB database..."
docker exec mongodb-dev mongosh --eval "use raganything_dev; db.createCollection('document_metadata')" > /dev/null 2>&1 || true

echo "🎉 Development environment setup complete!"
echo ""
echo "📋 Services running:"
echo "  - RAG-Anything: http://localhost:9621"
echo "  - Ollama: http://localhost:11434"
echo "  - Qdrant: http://localhost:6333"
echo "  - Redis: localhost:6379"
echo "  - MongoDB: localhost:27017 (admin/admin123)"
echo "  - Elasticsearch: http://localhost:9200"
echo "  - Kibana: http://localhost:5601"
echo "  - Prometheus: http://localhost:9090"
echo "  - Grafana: http://localhost:3000 (admin/admin)"
echo ""
echo "📁 External Storage:"
echo "  - Documents: Local storage (optional: uncomment MinIO/S3 in docker-compose)"
echo "  - Metadata: MongoDB (required)"
echo "  - Logs: Elasticsearch + Kibana"
echo "  - Metrics: Prometheus + Grafana"
echo "  - Cache: Redis"
echo "  - Vectors: Qdrant"
echo "  - Graph: Neo4j (your existing setup)"
echo ""
echo "🔧 To stop development environment:"
echo "  docker-compose -f docker-compose.dev.scalable.yml down"
echo ""
echo "🔧 To view logs:"
echo "  docker-compose -f docker-compose.dev.scalable.yml logs -f"
echo ""
echo "🔧 To scale services:"
echo "  docker-compose -f docker-compose.dev.scalable.yml up -d --scale raganything-dev-scalable=2"
