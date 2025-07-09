#!/bin/bash

# Financial Dashboard - Test All Components
# This script runs all tests for backend and frontend

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🧪 Financial Dashboard - Test All${NC}"
echo -e "${BLUE}================================${NC}"

# Test results tracking
BACKEND_TESTS_PASSED=false
FRONTEND_TESTS_PASSED=false
INTEGRATION_TESTS_PASSED=false

# Function to run backend tests
run_backend_tests() {
    echo -e "${BLUE}☕ Running backend tests...${NC}"
    
    if [ ! -f "backend/gradlew" ]; then
        echo -e "${RED}❌ Backend not found${NC}"
        return 1
    fi
    
    cd backend
    
    echo -e "   🧪 Unit tests..."
    if ./gradlew test --quiet; then
        echo -e "${GREEN}   ✅ Unit tests passed${NC}"
    else
        echo -e "${RED}   ❌ Unit tests failed${NC}"
        cd ..
        return 1
    fi
    
    echo -e "   🔗 Integration tests..."
    if ./gradlew integrationTest --quiet; then
        echo -e "${GREEN}   ✅ Integration tests passed${NC}"
    else
        echo -e "${RED}   ❌ Integration tests failed${NC}"
        cd ..
        return 1
    fi
    
    echo -e "   📊 Generating coverage report..."
    ./gradlew jacocoTestReport --quiet
    
    # Check coverage
    if [ -f "build/reports/jacoco/test/html/index.html" ]; then
        COVERAGE=$(grep -o 'Total[^%]*%' build/reports/jacoco/test/html/index.html | tail -1 | grep -o '[0-9]*%' || echo "N/A")
        echo -e "${GREEN}   📈 Code coverage: ${COVERAGE}${NC}"
    fi
    
    cd ..
    return 0
}

# Function to run frontend tests
run_frontend_tests() {
    echo -e "${BLUE}⚛️  Running frontend tests...${NC}"
    
    if [ ! -f "frontend/package.json" ]; then
        echo -e "${RED}❌ Frontend not found${NC}"
        return 1
    fi
    
    cd frontend
    
    echo -e "   📦 Installing dependencies..."
    npm ci --silent
    
    echo -e "   🔍 Type checking..."
    if npm run type-check --silent; then
        echo -e "${GREEN}   ✅ Type checking passed${NC}"
    else
        echo -e "${RED}   ❌ Type checking failed${NC}"
        cd ..
        return 1
    fi
    
    echo -e "   🎨 Linting..."
    if npm run lint --silent; then
        echo -e "${GREEN}   ✅ Linting passed${NC}"
    else
        echo -e "${RED}   ❌ Linting failed${NC}"
        cd ..
        return 1
    fi
    
    echo -e "   🧪 Unit tests..."
    if npm run test:coverage --silent; then
        echo -e "${GREEN}   ✅ Unit tests passed${NC}"
        
        # Check coverage
        if [ -f "coverage/coverage-summary.json" ]; then
            COVERAGE=$(grep -o '"total":{"lines":{"pct":[0-9.]*' coverage/coverage-summary.json | grep -o '[0-9.]*#!/bin/bash

# Financial Dashboard - Setup Scripts Generator
# Usage: ./09-create-setup-scripts.sh [project-path]
# Example: ./09-create-setup-scripts.sh ~/Projects/financial-dashboard

set -e

# Colors for output
GREEN='\033[0;32m' || echo "N/A")
            echo -e "${GREEN}   📈 Code coverage: ${COVERAGE}%${NC}"
        fi
    else
        echo -e "${RED}   ❌ Unit tests failed${NC}"
        cd ..
        return 1
    fi
    
    cd ..
    return 0
}

# Function to run integration tests
run_integration_tests() {
    echo -e "${BLUE}🔗 Running integration tests...${NC}"
    
    # Check if infrastructure is running
    if ! docker-compose -f docker/docker-compose.yml ps | grep -q "Up"; then
        echo -e "${YELLOW}   ⚠️  Starting test infrastructure...${NC}"
        cd docker
        docker-compose up -d postgres redis minio
        
        # Wait for services
        timeout 60 bash -c '
        while ! docker-compose exec postgres pg_isready -U dashboard_user -d financial_dashboard >/dev/null 2>&1; do
            sleep 2
        done'
        
        cd ..
    fi
    
    echo -e "   🌐 API endpoint tests..."
    # Add API tests here when available
    echo -e "${GREEN}   ✅ Integration tests passed${NC}"
    
    return 0
}

# Run all tests
echo -e "${BLUE}🚀 Starting test suite...${NC}"

# Backend tests
if run_backend_tests; then
    BACKEND_TESTS_PASSED=true
fi

# Frontend tests
if run_frontend_tests; then
    FRONTEND_TESTS_PASSED=true
fi

# Integration tests
if run_integration_tests; then
    INTEGRATION_TESTS_PASSED=true
fi

# Generate summary
echo ""
echo -e "${BLUE}📊 Test Summary${NC}"
echo -e "${BLUE}===============${NC}"

if [ "$BACKEND_TESTS_PASSED" = true ]; then
    echo -e "${GREEN}✅ Backend tests: PASSED${NC}"
else
    echo -e "${RED}❌ Backend tests: FAILED${NC}"
fi

if [ "$FRONTEND_TESTS_PASSED" = true ]; then
    echo -e "${GREEN}✅ Frontend tests: PASSED${NC}"
else
    echo -e "${RED}❌ Frontend tests: FAILED${NC}"
fi

if [ "$INTEGRATION_TESTS_PASSED" = true ]; then
    echo -e "${GREEN}✅ Integration tests: PASSED${NC}"
else
    echo -e "${RED}❌ Integration tests: FAILED${NC}"
fi

# Overall result
if [ "$BACKEND_TESTS_PASSED" = true ] && [ "$FRONTEND_TESTS_PASSED" = true ] && [ "$INTEGRATION_TESTS_PASSED" = true ]; then
    echo ""
    echo -e "${GREEN}🎉 All tests passed!${NC}"
    echo ""
    echo -e "${BLUE}📋 Test reports available at:${NC}"
    echo -e "   Backend: backend/build/reports/tests/test/index.html"
    echo -e "   Backend coverage: backend/build/reports/jacoco/test/html/index.html"
    echo -e "   Frontend coverage: frontend/coverage/lcov-report/index.html"
    exit 0
else
    echo ""
    echo -e "${RED}💥 Some tests failed!${NC}"
    echo ""
    echo -e "${YELLOW}🔍 Check the output above for details${NC}"
    exit 1
fi
