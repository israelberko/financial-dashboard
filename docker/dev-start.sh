#!/bin/bash

# Financial Dashboard - Development Environment Startup

set -e

echo "🚀 Starting Financial Dashboard Development Environment"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Create network if it doesn't exist
docker network create dashboard-network 2>/dev/null || true

# Start infrastructure services
echo "📦 Starting infrastructure services..."
docker-compose up -d postgres redis minio

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
timeout 60 bash -c '
while ! docker-compose exec postgres pg_isready -U dashboard_user -d financial_dashboard; do
    sleep 2
done'

timeout 30 bash -c '
while ! docker-compose exec redis redis-cli ping; do
    sleep 2
done'

timeout 60 bash -c '
while ! curl -f http://localhost:9000/minio/health/live 2>/dev/null; do
    sleep 2
done'

echo "✅ All services are ready!"
echo ""
echo "🌐 Service URLs:"
echo "  PostgreSQL: localhost:5432"
echo "  Redis: localhost:6379"
echo "  MinIO API: http://localhost:9000"
echo "  MinIO Console: http://localhost:9001"
echo ""
echo "🔑 Default Credentials:"
echo "  Database: dashboard_user / dashboard_pass"
echo "  MinIO: minioadmin / minioadmin"
echo ""
echo "📋 Next Steps:"
echo "  1. cd ../backend && ./gradlew bootRun"
echo "  2. cd ../frontend && npm install && npm run dev"
