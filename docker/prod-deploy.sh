#!/bin/bash

# Financial Dashboard - Production Deployment Script

set -e

echo "🚀 Deploying Financial Dashboard to Production"

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Please copy .env.example to .env and configure it."
    exit 1
fi

# Load environment variables
export $(cat .env | grep -v '^#' | xargs)

# Validate required environment variables
required_vars=(
    "DB_PASSWORD"
    "JWT_SECRET" 
    "MINIO_ACCESS_KEY"
    "MINIO_SECRET_KEY"
)

for var in "${required_vars[@]}"; do
    if [ -z "${!var}" ]; then
        echo "❌ Required environment variable $var is not set"
        exit 1
    fi
done

# Build and deploy
echo "🔨 Building application images..."
docker-compose -f docker-compose.prod.yml build

echo "🚀 Starting production services..."
docker-compose -f docker-compose.prod.yml up -d

echo "⏳ Waiting for services to be healthy..."
sleep 30

# Check health
if curl -f http://localhost/health >/dev/null 2>&1; then
    echo "✅ Application is healthy and running"
    echo "🌐 Application URL: http://localhost"
else
    echo "❌ Application health check failed"
    echo "📋 Check logs: docker-compose -f docker-compose.prod.yml logs"
    exit 1
fi

echo ""
echo "🎉 Production deployment completed successfully!"
echo ""
echo "📋 Management Commands:"
echo "  View logs: docker-compose -f docker-compose.prod.yml logs -f"
echo "  Stop services: docker-compose -f docker-compose.prod.yml down"
echo "  Restart: docker-compose -f docker-compose.prod.yml restart"
