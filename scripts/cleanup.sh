#!/bin/bash

# Financial Dashboard - Cleanup Script
# This script cleans up development artifacts and Docker resources

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🧹 Financial Dashboard - Cleanup${NC}"
echo -e "${BLUE}================================${NC}"

# Parse command line arguments
CLEAN_DOCKER=false
CLEAN_DEPS=false
CLEAN_BUILDS=false
CLEAN_ALL=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --docker)
            CLEAN_DOCKER=true
            shift
            ;;
        --deps)
            CLEAN_DEPS=true
            shift
            ;;
        --builds)
            CLEAN_BUILDS=true
            shift
            ;;
        --all)
            CLEAN_ALL=true
            shift
            ;;
        --help)
            echo "Usage: $0 [options]"
            echo "Options:"
            echo "  --docker    Clean Docker containers, images, and volumes"
            echo "  --deps      Clean dependency caches (node_modules, .gradle)"
            echo "  --builds    Clean build artifacts (dist, build dirs)"
            echo "  --all       Clean everything"
            echo "  --help      Show this help message"
            exit 0
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# If no options provided, ask user
if [ "$CLEAN_DOCKER" = false ] && [ "$CLEAN_DEPS" = false ] && [ "$CLEAN_BUILDS" = false ] && [ "$CLEAN_ALL" = false ]; then
    echo -e "${YELLOW}What would you like to clean?${NC}"
    echo "1. Build artifacts only"
    echo "2. Dependencies and caches"
    echo "3. Docker resources"
    echo "4. Everything"
    echo "5. Cancel"
    
    read -p "Enter your choice (1-5): " choice
    
    case $choice in
        1) CLEAN_BUILDS=true ;;
        2) CLEAN_DEPS=true ;;
        3) CLEAN_DOCKER=true ;;
        4) CLEAN_ALL=true ;;
        5) echo "Cancelled"; exit 0 ;;
        *) echo -e "${RED}Invalid choice${NC}"; exit 1 ;;
    esac
fi

# Set all flags if cleaning everything
if [ "$CLEAN_ALL" = true ]; then
    CLEAN_DOCKER=true
    CLEAN_DEPS=true
    CLEAN_BUILDS=true
fi

# Clean build artifacts
if [ "$CLEAN_BUILDS" = true ]; then
    echo -e "${BLUE}🗑️  Cleaning build artifacts...${NC}"
    
    # Backend build artifacts
    if [ -d "backend/build" ]; then
        rm -rf backend/build
        echo -e "${GREEN}   ✅ Removed backend/build${NC}"
    fi
    
    # Frontend build artifacts
    if [ -d "frontend/dist" ]; then
        rm -rf frontend/dist
        echo -e "${GREEN}   ✅ Removed frontend/dist${NC}"
    fi
    
    # Coverage reports
    if [ -d "frontend/coverage" ]; then
        rm -rf frontend/coverage
        echo -e "${GREEN}   ✅ Removed frontend/coverage${NC}"
    fi
    
    # Log files
    find . -name "*.log" -type f -delete 2>/dev/null || true
    echo -e "${GREEN}   ✅ Removed log files${NC}"
fi

# Clean dependencies and caches
if [ "$CLEAN_DEPS" = true ]; then
    echo -e "${BLUE}📦 Cleaning dependencies and caches...${NC}"
    
    # Node.js dependencies
    if [ -d "frontend/node_modules" ]; then
        rm -rf frontend/node_modules
        echo -e "${GREEN}   ✅ Removed frontend/node_modules${NC}"
    fi
    
    # npm cache
    if command -v npm >/dev/null 2>&1; then
        npm cache clean --force 2>/dev/null || true
        echo -e "${GREEN}   ✅ Cleaned npm cache${NC}"
    fi
    
    # Gradle cache
    if [ -d "$HOME/.gradle/caches" ]; then
        rm -rf "$HOME/.gradle/caches"
        echo -e "${GREEN}   ✅ Cleaned Gradle cache${NC}"
    fi
    
    # Backend .gradle directory
    if [ -d "backend/.gradle" ]; then
        rm -rf backend/.gradle
        echo -e "${GREEN}   ✅ Removed backend/.gradle${NC}"
    fi
fi

# Clean Docker resources
if [ "$CLEAN_DOCKER" = true ]; then
    echo -e "${BLUE}🐳 Cleaning Docker resources...${NC}"
    
    # Stop and remove containers
    if command -v docker-compose >/dev/null 2>&1; then
        echo -e "   🛑 Stopping containers..."
        cd docker
        docker-compose down 2>/dev/null || true
        cd ..
        echo -e "${GREEN}   ✅ Stopped containers${NC}"
    fi
    
    # Remove project containers
    PROJECT_CONTAINERS=$(docker ps -a --filter "name=financial-dashboard" --format "{{.Names}}" 2>/dev/null || true)
    if [ -n "$PROJECT_CONTAINERS" ]; then
        echo -e "   🗑️  Removing project containers..."
        echo "$PROJECT_CONTAINERS" | xargs docker rm -f 2>/dev/null || true
        echo -e "${GREEN}   ✅ Removed project containers${NC}"
    fi
    
    # Remove project images
    PROJECT_IMAGES=$(docker images --filter "reference=financial-dashboard*" --format "{{.Repository}}:{{.Tag}}" 2>/dev/null || true)
    if [ -n "$PROJECT_IMAGES" ]; then
        echo -e "   🗑️  Removing project images..."
        echo "$PROJECT_IMAGES" | xargs docker rmi -f 2>/dev/null || true
        echo -e "${GREEN}   ✅ Removed project images${NC}"
    fi
    
    # Remove volumes
    PROJECT_VOLUMES=$(docker volume ls --filter "name=financial-dashboard" --format "{{.Name}}" 2>/dev/null || true)
    if [ -n "$PROJECT_VOLUMES" ]; then
        echo -e "   🗑️  Removing project volumes..."
        echo "$PROJECT_VOLUMES" | xargs docker volume rm 2>/dev/null || true
        echo -e "${GREEN}   ✅ Removed project volumes${NC}"
    fi
    
    # Remove network
    if docker network ls | grep -q "dashboard-network"; then
        docker network rm dashboard-network 2>/dev/null || true
        echo -e "${GREEN}   ✅ Removed dashboard-network${NC}"
    fi
    
    # Clean Docker system (optional)
    read -p "Clean Docker system (unused images, containers, networks)? (y/N): " clean_system
    if [[ $clean_system =~ ^[Yy]$ ]]; then
        docker system prune -f
        echo -e "${GREEN}   ✅ Cleaned Docker system${NC}"
    fi
fi

# Clean temporary files
echo -e "${BLUE}🧽 Cleaning temporary files...${NC}"

# Remove OS-specific files
find . -name ".DS_Store" -type f -delete 2>/dev/null || true
find . -name "Thumbs.db" -type f -delete 2>/dev/null || true
find . -name "*.tmp" -type f -delete 2>/dev/null || true

echo -e "${GREEN}   ✅ Removed temporary files${NC}"

# Calculate space freed
if command -v du >/dev/null 2>&1; then
    CURRENT_SIZE=$(du -sh . 2>/dev/null | cut -f1 || echo "unknown")
    echo -e "${GREEN}📊 Current project size: ${CURRENT_SIZE}${NC}"
fi

echo ""
echo -e "${GREEN}🎉 Cleanup completed!${NC}"
echo ""
echo -e "${BLUE}💡 To restore development environment:${NC}"
echo -e "   ./scripts/setup-dev.sh"
echo ""
echo -e "${BLUE}💡 To rebuild everything:${NC}"
echo -e "   ./scripts/build-all.sh"
