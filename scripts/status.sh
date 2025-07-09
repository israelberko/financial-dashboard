#!/bin/bash

# Financial Dashboard - Project Status
# This script shows the current status of all project components

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}📊 Financial Dashboard - Project Status${NC}"
echo -e "${BLUE}======================================${NC}"

# Function to check service status
check_service_status() {
    local service=$1
    local port=$2
    
    if curl -s "http://localhost:$port" >/dev/null 2>&1; then
        echo -e "${GREEN}✅ $service (port $port)${NC}"
    else
        echo -e "${RED}❌ $service (port $port)${NC}"
    fi
}

# Function to check Docker container status
check_container_status() {
    local container=$1
    
    if docker ps | grep -q "$container"; then
        STATUS=$(docker ps --filter "name=$container" --format "{{.Status}}")
        echo -e "${GREEN}✅ $container: $STATUS${NC}"
    elif docker ps -a | grep -q "$container"; then
        STATUS=$(docker ps -a --filter "name=$container" --format "{{.Status}}")
        echo -e "${RED}❌ $container: $STATUS${NC}"
    else
        echo -e "${YELLOW}⚠️  $container: Not found${NC}"
    fi
}

# Check Git status
echo -e "${BLUE}📁 Git Repository${NC}"
if [ -d ".git" ]; then
    BRANCH=$(git branch --show-current 2>/dev/null || echo "unknown")
    COMMITS=$(git rev-list --count HEAD 2>/dev/null || echo "0")
    MODIFIED=$(git status --porcelain 2>/dev/null | wc -l || echo "0")
    
    echo -e "   Branch: ${GREEN}$BRANCH${NC}"
    echo -e "   Commits: $COMMITS"
    if [ "$MODIFIED" -gt 0 ]; then
        echo -e "   Modified files: ${YELLOW}$MODIFIED${NC}"
    else
        echo -e "   Working directory: ${GREEN}clean${NC}"
    fi
else
    echo -e "${RED}❌ Not a git repository${NC}"
fi

echo ""

# Check project structure
echo -e "${BLUE}📁 Project Structure${NC}"
if [ -d "backend" ]; then
    echo -e "${GREEN}✅ Backend directory${NC}"
else
    echo -e "${RED}❌ Backend directory${NC}"
fi

if [ -d "frontend" ]; then
    echo -e "${GREEN}✅ Frontend directory${NC}"
else
    echo -e "${RED}❌ Frontend directory${NC}"
fi

if [ -d "docker" ]; then
    echo -e "${GREEN}✅ Docker directory${NC}"
else
    echo -e "${RED}❌ Docker directory${NC}"
fi

if [ -d "docs" ]; then
    echo -e "${GREEN}✅ Documentation directory${NC}"
else
    echo -e "${RED}❌ Documentation directory${NC}"
fi

echo ""

# Check Docker status
echo -e "${BLUE}🐳 Docker Infrastructure${NC}"
if command -v docker >/dev/null 2>&1; then
    if docker info >/dev/null 2>&1; then
        echo -e "${GREEN}✅ Docker daemon running${NC}"
        
        # Check containers
        check_container_status "financial-dashboard-postgres"
        check_container_status "financial-dashboard-redis"
        check_container_status "financial-dashboard-minio"
        check_container_status "financial-dashboard-backend"
        check_container_status "financial-dashboard-frontend"
        
        # Check network
        if docker network ls | grep -q "dashboard-network"; then
            echo -e "${GREEN}✅ Dashboard network exists${NC}"
        else
            echo -e "${YELLOW}⚠️  Dashboard network not found${NC}"
        fi
        
        # Check volumes
        VOLUMES=$(docker volume ls --filter "name=financial-dashboard" --format "{{.Name}}" | wc -l)
        if [ "$VOLUMES" -gt 0 ]; then
            echo -e "${GREEN}✅ $VOLUMES Docker volumes${NC}"
        else
            echo -e "${YELLOW}⚠️  No Docker volumes found${NC}"
        fi
    else
        echo -e "${RED}❌ Docker daemon not running${NC}"
    fi
else
    echo -e "${RED}❌ Docker not installed${NC}"
fi

echo ""

# Check services
echo -e "${BLUE}🌐 Service Status${NC}"
check_service_status "PostgreSQL" 5432
check_service_status "Redis" 6379
check_service_status "MinIO API" 9000
check_service_status "MinIO Console" 9001
check_service_status "Backend API" 8080
check_service_status "Frontend" 3000

echo ""

# Check backend status
echo -e "${BLUE}☕ Backend Status${NC}"
if [ -f "backend/gradlew" ]; then
    echo -e "${GREEN}✅ Gradle wrapper exists${NC}"
    
    if [ -d "backend/build" ]; then
        JAR_COUNT=$(find backend/build/libs -name "*.jar" 2>/dev/null | wc -l)
        if [ "$JAR_COUNT" -gt 0 ]; then
            echo -e "${GREEN}✅ Built JAR files: $JAR_COUNT${NC}"
        else
            echo -e "${YELLOW}⚠️  No JAR files found${NC}"
        fi
    else
        echo -e "${YELLOW}⚠️  No build directory${NC}"
    fi
    
    # Check test reports
    if [ -f "backend/build/reports/tests/test/index.html" ]; then
        echo -e "${GREEN}✅ Test reports available${NC}"
    else
        echo -e "${YELLOW}⚠️  No test reports${NC}"
    fi
else
    echo -e "${RED}❌ Backend not initialized${NC}"
fi

echo ""

# Check frontend status
echo -e "${BLUE}⚛️  Frontend Status${NC}"
if [ -f "frontend/package.json" ]; then
    echo -e "${GREEN}✅ Package.json exists${NC}"
    
    if [ -d "frontend/node_modules" ]; then
        DEPS_COUNT=$(ls frontend/node_modules 2>/dev/null | wc -l)
        echo -e "${GREEN}✅ Dependencies installed: $DEPS_COUNT packages${NC}"
    else
        echo -e "${YELLOW}⚠️  Dependencies not installed${NC}"
    fi
    
    if [ -d "frontend/dist" ]; then
        DIST_SIZE=$(du -sh frontend/dist 2>/dev/null | cut -f1)
        echo -e "${GREEN}✅ Production build: $DIST_SIZE${NC}"
    else
        echo -e "${YELLOW}⚠️  No production build${NC}"
    fi
    
    # Check coverage reports
    if [ -d "frontend/coverage" ]; then
        echo -e "${GREEN}✅ Coverage reports available${NC}"
    else
        echo -e "${YELLOW}⚠️  No coverage reports${NC}"
    fi
else
    echo -e "${RED}❌ Frontend not initialized${NC}"
fi

echo ""

# Check documentation
echo -e "${BLUE}📚 Documentation Status${NC}"
DOCS_COUNT=0

if [ -f "README.md" ]; then
    echo -e "${GREEN}✅ Main README${NC}"
    ((DOCS_COUNT++))
fi

if [ -f "docs/architecture/system-overview.md" ]; then
    echo -e "${GREEN}✅ Architecture documentation${NC}"
    ((DOCS_COUNT++))
fi

if [ -f "docs/api/README.md" ]; then
    echo -e "${GREEN}✅ API documentation${NC}"
    ((DOCS_COUNT++))
fi

if [ -f "docs/development/setup-guide.md" ]; then
    echo -e "${GREEN}✅ Development guide${NC}"
    ((DOCS_COUNT++))
fi

if [ -f "docs/user/user-guide.md" ]; then
    echo -e "${GREEN}✅ User guide${NC}"
    ((DOCS_COUNT++))
fi

echo -e "   Total documentation files: $DOCS_COUNT"

echo ""

# Project metrics
echo -e "${BLUE}📊 Project Metrics${NC}"

# Lines of code
if command -v find >/dev/null 2>&1 && command -v wc >/dev/null 2>&1; then
    KOTLIN_LINES=$(find backend/src -name "*.kt" -exec wc -l {} \; 2>/dev/null | awk '{total += $1} END {print total+0}')
    TS_LINES=$(find frontend/src -name "*.ts" -o -name "*.tsx" -exec wc -l {} \; 2>/dev/null | awk '{total += $1} END {print total+0}')
    
    echo -e "   Kotlin lines: ${KOTLIN_LINES:-0}"
    echo -e "   TypeScript lines: ${TS_LINES:-0}"
fi

# Project size
if command -v du >/dev/null 2>&1; then
    PROJECT_SIZE=$(du -sh . 2>/dev/null | cut -f1)
    echo -e "   Project size: $PROJECT_SIZE"
fi

# File counts
if command -v find >/dev/null 2>&1; then
    KOTLIN_FILES=$(find backend/src -name "*.kt" 2>/dev/null | wc -l)
    TS_FILES=$(find frontend/src -name "*.ts" -o -name "*.tsx" 2>/dev/null | wc -l)
    
    echo -e "   Kotlin files: $KOTLIN_FILES"
    echo -e "   TypeScript files: $TS_FILES"
fi

echo ""

# Quick health check
echo -e "${BLUE}🏥 Quick Health Check${NC}"

HEALTH_SCORE=0
TOTAL_CHECKS=10

# Check if basic structure exists
[ -d "backend" ] && ((HEALTH_SCORE++))
[ -d "frontend" ] && ((HEALTH_SCORE++))
[ -d "docker" ] && ((HEALTH_SCORE++))
[ -f "README.md" ] && ((HEALTH_SCORE++))

# Check if Docker is working
if docker info >/dev/null 2>&1; then
    ((HEALTH_SCORE++))
    
    # Check key containers
    docker ps | grep -q "financial-dashboard-postgres" && ((HEALTH_SCORE++))
    docker ps | grep -q "financial-dashboard-redis" && ((HEALTH_SCORE++))
    docker ps | grep -q "financial-dashboard-minio" && ((HEALTH_SCORE++))
fi

# Check if builds exist
[ -d "backend/build" ] && ((HEALTH_SCORE++))
[ -d "frontend/dist" ] && ((HEALTH_SCORE++))

HEALTH_PERCENT=$((HEALTH_SCORE * 100 / TOTAL_CHECKS))

if [ $HEALTH_PERCENT -ge 80 ]; then
    echo -e "${GREEN}✅ Project health: $HEALTH_PERCENT% (Excellent)${NC}"
elif [ $HEALTH_PERCENT -ge 60 ]; then
    echo -e "${YELLOW}⚠️  Project health: $HEALTH_PERCENT% (Good)${NC}"
elif [ $HEALTH_PERCENT -ge 40 ]; then
    echo -e "${YELLOW}⚠️  Project health: $HEALTH_PERCENT% (Fair)${NC}"
else
    echo -e "${RED}❌ Project health: $HEALTH_PERCENT% (Poor)${NC}"
fi

echo ""

# Recommendations
echo -e "${BLUE}💡 Recommendations${NC}"

if [ ! -d "backend/build" ]; then
    echo -e "   📦 Run: ./scripts/build-all.sh"
fi

if docker ps | grep -q "financial-dashboard" | wc -l | grep -q "0"; then
    echo -e "   🐳 Run: ./scripts/setup-dev.sh"
fi

if [ ! -d "frontend/node_modules" ]; then
    echo -e "   📦 Run: cd frontend && npm install"
fi

if git status --porcelain 2>/dev/null | grep -q .; then
    echo -e "   📝 Commit your changes: git add . && git commit"
fi

echo ""
echo -e "${GREEN}✨ Status check complete!${NC}"
