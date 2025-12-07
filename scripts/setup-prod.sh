#!/bin/bash

# ========================================
# Production Environment Setup Script
# ========================================

echo "🚀 Setting up RAG-Anything Production Environment..."

# Create production directories
echo "📁 Creating production directories..."
mkdir -p rag_storage
mkdir -p output
mkdir -p logs
mkdir -p documents
mkdir -p ssl

# Copy production environment file
echo "⚙️ Setting up production environment..."
cp env.prod .env

# Generate SSL certificates (if not exists)
if [ ! -f ssl/cert.pem ] || [ ! -f ssl/key.pem ]; then
    echo "🔐 Generating SSL certificates..."
    openssl req -x509 -newkey rsa:4096 -keyout ssl/key.pem -out ssl/cert.pem -days 365 -nodes -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
fi

# Create Nginx configuration
echo "🌐 Creating Nginx configuration..."
cat > nginx.prod.conf << 'EOF'
events {
    worker_connections 1024;
}

http {
    upstream raganything {
        server raganything-prod:9621;
    }

    server {
        listen 80;
        server_name localhost;
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl;
        server_name localhost;

        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;

        location / {
            proxy_pass http://raganything;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }
    }
}
EOF

# Start production services
echo "🐳 Starting production services..."
docker-compose -f docker-compose.prod.yml up -d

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

# Check RAG-Anything
if curl -s http://localhost:9621/health > /dev/null; then
    echo "✅ RAG-Anything is running"
else
    echo "❌ RAG-Anything is not responding"
fi

# Pull required Ollama models
echo "📥 Pulling required Ollama models..."
docker exec ollama-prod ollama pull llama3.1:latest
docker exec ollama-prod ollama pull bge-m3:latest

# Setup monitoring
echo "📊 Setting up monitoring..."
docker exec redis-prod redis-cli CONFIG SET maxmemory-policy allkeys-lru

echo "🎉 Production environment setup complete!"
echo ""
echo "📋 Services running:"
echo "  - RAG-Anything: https://localhost (SSL enabled)"
echo "  - RAG-Anything (Direct): http://localhost:9621"
echo "  - Ollama: http://localhost:11434"
echo "  - Qdrant: http://localhost:6333"
echo "  - Redis: localhost:6379"
echo ""
echo "📁 Directories created:"
echo "  - rag_storage/ (RAG storage)"
echo "  - output/ (Parsed documents)"
echo "  - logs/ (Application logs)"
echo "  - documents/ (Upload documents here)"
echo "  - ssl/ (SSL certificates)"
echo ""
echo "🔧 To stop production environment:"
echo "  docker-compose -f docker-compose.prod.yml down"
echo ""
echo "🔧 To view logs:"
echo "  docker-compose -f docker-compose.prod.yml logs -f"
echo ""
echo "🔧 To scale services:"
echo "  docker-compose -f docker-compose.prod.yml up -d --scale raganything-prod=3"
