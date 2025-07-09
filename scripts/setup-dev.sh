#!/bin/bash

# Financial Dashboard - Development Environment Setup
# This script sets up the complete development environment

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🚀 Financial Dashboard - Development Setup${NC}"
echo -e "${BLUE}=========================================${NC}"

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check version
check_version() {
    local cmd="$1"
    local min_version="$2"
    local current_version="$3"
    
    if ! command_exists "$cmd"; then
        echo -e "${RED}❌ $cmd is not installed${NC}"
        return 1
    fi
    
    echo -e "${GREEN}✅ $cmd is installed${NC}"
    return 0
}

# Check prerequisites
echo -e "${BLUE}🔍 Checking prerequisites...${NC}"

# Check Java
if check_version "java" "17" "$(java -version 2>&1 | head -n 1)"; then
    JAVA_VERSION=$(java -version 2>&1 | head -n 1 | cut -d'"' -f2)
    echo -e "   Version: $JAVA_VERSION"
else
    echo -e "${YELLOW}💡 Install Java 17: https://adoptium.net/${NC}"
    exit 1
fi

# Check Node.js
if check_version "node" "18" "$(node --version 2>/dev/null)"; then
    NODE_VERSION=$(node --version)
    echo -e "   Version: $NODE_VERSION"
else
    echo -e "${YELLOW}💡 Install Node.js 18+: https://nodejs.org/${NC}"
    exit 1
fi

# Check Docker
if check_version "docker" "" ""; then
    DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
    echo -e "   Version: $DOCKER_VERSION"
else
    echo -e "${YELLOW}💡 Install Docker: https://docs.docker.com/get-docker/${NC}"
    exit 1
fi

# Check Docker Compose
if check_version "docker-compose" "" ""; then
    COMPOSE_VERSION=$(docker-compose --version | cut -d' ' -f3 | cut -d',' -f1)
    echo -e "   Version: $COMPOSE_VERSION"
else
    echo -e "${YELLOW}💡 Install Docker Compose: https://docs.docker.com/compose/install/${NC}"
    exit 1
fi

# Check Git
if check_version "git" "" ""; then
    GIT_VERSION=$(git --version | cut -d' ' -f3)
    echo -e "   Version: $GIT_VERSION"
else
    echo -e "${YELLOW}💡 Install Git: https://git-scm.com/${NC}"
    exit 1
fi

echo -e "${GREEN}✅ All prerequisites are installed${NC}"
echo ""

# Check if Docker is running
echo -e "${BLUE}🐳 Checking Docker status...${NC}"
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}❌ Docker is not running. Please start Docker first.${NC}"
    exit 1
fi
echo -e "${GREEN}✅ Docker is running${NC}"

# Create network if it doesn't exist
echo -e "${BLUE}🌐 Creating Docker network...${NC}"
docker network create dashboard-network 2>/dev/null || echo -e "${YELLOW}ℹ️  Network already exists${NC}"

# Start infrastructure services
echo -e "${BLUE}📦 Starting infrastructure services...${NC}"
cd docker
docker-compose up -d postgres redis minio

# Wait for services to be healthy
echo -e "${BLUE}⏳ Waiting for services to be ready...${NC}"

# Wait for PostgreSQL
echo -e "   Waiting for PostgreSQL..."
timeout 60 bash -c '
while ! docker-compose exec postgres pg_isready -U dashboard_user -d financial_dashboard >/dev/null 2>&1; do
    sleep 2
done' || {
    echo -e "${RED}❌ PostgreSQL failed to start${NC}"
    exit 1
}
echo -e "${GREEN}   ✅ PostgreSQL is ready${NC}"

# Wait for Redis
echo -e "   Waiting for Redis..."
timeout 30 bash -c '
while ! docker-compose exec redis redis-cli ping >/dev/null 2>&1; do
    sleep 2
done' || {
    echo -e "${RED}❌ Redis failed to start${NC}"
    exit 1
}
echo -e "${GREEN}   ✅ Redis is ready${NC}"

# Wait for MinIO
echo -e "   Waiting for MinIO..."
timeout 60 bash -c '
while ! curl -f http://localhost:9000/minio/health/live >/dev/null 2>&1; do
    sleep 2
done' || {
    echo -e "${RED}❌ MinIO failed to start${NC}"
    exit 1
}
echo -e "${GREEN}   ✅ MinIO is ready${NC}"

# Go back to project root
cd ..

# Backend setup
echo -e "${BLUE}☕ Setting up backend...${NC}"
if [ -f "backend/gradlew" ]; then
    cd backend
    chmod +x gradlew
    
    echo -e "   📦 Downloading dependencies..."
    ./gradlew build -x test --quiet
    
    echo -e "   🧪 Running tests..."
    ./gradlew test --quiet
    
    cd ..
    echo -e "${GREEN}   ✅ Backend setup complete${NC}"
else
    echo -e "${YELLOW}   ⚠️  Backend not initialized yet${NC}"
fi

# Frontend setup
echo -e "${BLUE}⚛️  Setting up frontend...${NC}"
if [ -f "frontend/package.json" ]; then
    cd frontend
    
    echo -e "   📦 Installing dependencies..."
    npm install --silent
    
    echo -e "   🧪 Running tests..."
    npm run test --silent
    
    cd ..
    echo -e "${GREEN}   ✅ Frontend setup complete${NC}"
else
    echo -e "${YELLOW}   ⚠️  Frontend not initialized yet${NC}"
fi

# Create .env file if it doesn't exist
if [ ! -f "docker/.env" ]; then
    echo -e "${BLUE}📝 Creating environment file...${NC}"
    cp docker/.env.example docker/.env
    echo -e "${YELLOW}   ⚠️  Please edit docker/.env with your configuration${NC}"
fi

echo -e "${GREEN}🎉 Development environment setup complete!${NC}"
echo ""
echo -e "${BLUE}📋 Next steps:${NC}"
echo -e "1. ${YELLOW}Backend development:${NC} cd backend && ./gradlew bootRun"
echo -e "2. ${YELLOW}Frontend development:${NC} cd frontend && npm run dev"
echo -e "3. ${YELLOW}View application:${NC} http://localhost:3000"
echo ""
echo -e "${BLUE}🌐 Service URLs:${NC}"
echo -e "   PostgreSQL: localhost:5432 (dashboard_user/dashboard_pass)"
echo -e "   Redis: localhost:6379"
echo -e "   MinIO API: http://localhost:9000"
echo -e "   MinIO Console: http://localhost:9001 (minioadmin/minioadmin)"
echo -e "   Backend API: http://localhost:8080 (when running)"
echo -e "   Frontend: http://localhost:3000 (when running)"
echo ""
echo -e "${BLUE}🛠️  Useful commands:${NC}"
echo -e "   Stop services: cd docker && docker-compose down"
echo -e "   View logs: cd docker && docker-compose logs -f"
echo -e "   Reset data: cd docker && docker-compose down -v"
