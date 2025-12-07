#!/bin/bash

# ========================================
# Development Environment Setup Script
# ========================================

echo "🚀 Setting up RAG-Anything Development Environment..."

# Create development directories
echo "📁 Creating development directories..."
mkdir -p rag_storage_dev
mkdir -p output_dev
mkdir -p logs_dev
mkdir -p documents

# Copy development environment file
echo "⚙️ Setting up development environment..."
cp env.dev .env

# Start development services
echo "🐳 Starting development services..."
docker-compose -f docker-compose.dev.yml up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 10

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

# Pull required Ollama models
echo "📥 Pulling required Ollama models..."
docker exec ollama-dev ollama pull llama3.1:latest
docker exec ollama-dev ollama pull bge-m3:latest

echo "🎉 Development environment setup complete!"
echo ""
echo "📋 Services running:"
echo "  - RAG-Anything: http://localhost:9621"
echo "  - Ollama: http://localhost:11434"
echo "  - Qdrant: http://localhost:6333"
echo "  - Redis: localhost:6379"
echo ""
echo "📁 Directories created:"
echo "  - rag_storage_dev/ (RAG storage)"
echo "  - output_dev/ (Parsed documents)"
echo "  - logs_dev/ (Application logs)"
echo "  - documents/ (Upload documents here)"
echo ""
echo "🔧 To stop development environment:"
echo "  docker-compose -f docker-compose.dev.yml down"
echo ""
echo "🔧 To view logs:"
echo "  docker-compose -f docker-compose.dev.yml logs -f"
