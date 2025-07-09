#!/bin/bash

# Financial Dashboard - Build All Components
# This script builds both backend and frontend applications

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🔨 Financial Dashboard - Build All${NC}"
echo -e "${BLUE}=================================${NC}"

# Function to check if we're in the right directory
check_project_structure() {
    if [ ! -d "backend" ] || [ ! -d "frontend" ]; then
        echo -e "${RED}❌ This script must be run from the project root${NC}"
        echo -e "${YELLOW}💡 Expected structure: ./backend/ and ./frontend/${NC}"
        exit 1
    fi
}

# Check project structure
check_project_structure

# Build backend
echo -e "${BLUE}☕ Building backend...${NC}"
if [ -f "backend/gradlew" ]; then
    cd backend
    
    echo -e "   🧹 Cleaning previous builds..."
    ./gradlew clean --quiet
    
    echo -e "   🧪 Running tests..."
    ./gradlew test
    
    echo -e "   📦 Building JAR..."
    ./gradlew build -x test
    
    # Check if JAR was created
    if ls build/libs/*.jar 1> /dev/null 2>&1; then
        JAR_FILE=$(ls build/libs/*.jar | head -n1)
        JAR_SIZE=$(du -h "$JAR_FILE" | cut -f1)
        echo -e "${GREEN}   ✅ Backend build successful (${JAR_SIZE})${NC}"
    else
        echo -e "${RED}   ❌ Backend build failed - no JAR found${NC}"
        exit 1
    fi
    
    cd ..
else
    echo -e "${RED}❌ Backend not found or not initialized${NC}"
    exit 1
fi

# Build frontend
echo -e "${BLUE}⚛️  Building frontend...${NC}"
if [ -f "frontend/package.json" ]; then
    cd frontend
    
    echo -e "   📦 Installing dependencies..."
    npm ci --silent
    
    echo -e "   🧪 Running tests..."
    npm run test --run
    
    echo -e "   🏗️  Building production bundle..."
    npm run build
    
    # Check if build was created
    if [ -d "dist" ] && [ "$(ls -A dist)" ]; then
        DIST_SIZE=$(du -sh dist | cut -f1)
        echo -e "${GREEN}   ✅ Frontend build successful (${DIST_SIZE})${NC}"
    else
        echo -e "${RED}   ❌ Frontend build failed - no dist folder${NC}"
        exit 1
    fi
    
    cd ..
else
    echo -e "${RED}❌ Frontend not found or not initialized${NC}"
    exit 1
fi

# Build Docker images
echo -e "${BLUE}🐳 Building Docker images...${NC}"

echo -e "   🔨 Building backend image..."
if docker build -f docker/Dockerfile.backend -t financial-dashboard-backend:latest . --quiet; then
    echo -e "${GREEN}   ✅ Backend image built${NC}"
else
    echo -e "${RED}   ❌ Backend image build failed${NC}"
    exit 1
fi

echo -e "   🔨 Building frontend image..."
if docker build -f docker/Dockerfile.frontend -t financial-dashboard-frontend:latest . --quiet; then
    echo -e "${GREEN}   ✅ Frontend image built${NC}"
else
    echo -e "${RED}   ❌ Frontend image build failed${NC}"
    exit 1
fi

# Create build summary
echo ""
echo -e "${GREEN}🎉 Build completed successfully!${NC}"
echo ""
echo -e "${BLUE}📋 Build artifacts:${NC}"
echo -e "   Backend JAR: $(ls backend/build/libs/*.jar | head -n1)"
echo -e "   Frontend dist: frontend/dist/"
echo -e "   Docker images: financial-dashboard-backend:latest, financial-dashboard-frontend:latest"
echo ""
echo -e "${BLUE}🚀 Next steps:${NC}"
echo -e "   Test locally: cd docker && docker-compose --profile full-stack up"
echo -e "   Deploy: Use the built images for deployment"
echo ""
echo -e "${BLUE}🔍 Verification commands:${NC}"
echo -e "   Backend: java -jar backend/build/libs/*.jar --version"
echo -e "   Frontend: serve -s frontend/dist"
echo -e "   Images: docker images | grep financial-dashboard"
