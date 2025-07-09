# Development Scripts

This directory contains utility scripts for the Financial Dashboard project.

## Available Scripts

### 🚀 Setup and Development

#### `setup-dev.sh`
Complete development environment setup.
```bash
./scripts/setup-dev.sh
```

**What it does:**
- Checks all prerequisites (Java, Node.js, Docker, Git)
- Starts infrastructure services (PostgreSQL, Redis, MinIO)
- Sets up backend and frontend dependencies
- Runs initial tests
- Creates environment configuration

#### `build-all.sh`
Builds all project components.
```bash
./scripts/build-all.sh
```

**What it does:**
- Cleans previous builds
- Runs all tests
- Builds backend JAR
- Builds frontend production bundle
- Creates Docker images
- Generates build summary

#### `test-all.sh`
Runs comprehensive test suite.
```bash
./scripts/test-all.sh
```

**What it does:**
- Backend unit and integration tests
- Frontend type checking, linting, and unit tests
- Integration tests with real services
- Generates coverage reports
- Provides detailed test summary

### 🔧 Maintenance

#### `status.sh`
Shows current project status.
```bash
./scripts/status.sh
```

**What it shows:**
- Git repository status
- Project structure validation
- Docker infrastructure status
- Service availability
- Build artifacts status
- Project health score
- Actionable recommendations

#### `cleanup.sh`
Cleans up development artifacts.
```bash
# Interactive mode
./scripts/cleanup.sh

# Specific cleanup
./scripts/cleanup.sh --builds     # Clean build artifacts
./scripts/cleanup.sh --deps       # Clean dependencies
./scripts/cleanup.sh --docker     # Clean Docker resources
./scripts/cleanup.sh --all        # Clean everything
```

**Cleanup options:**
- **Builds**: JAR files, dist folders, coverage reports
- **Dependencies**: node_modules, Gradle cache
- **Docker**: Containers, images, volumes, networks
- **All**: Everything above

## Script Usage Examples

### Daily Development Workflow

```bash
# Morning setup
./scripts/status.sh                # Check current state
./scripts/setup-dev.sh            # Start services if needed

# Development cycle
# ... make changes ...
./scripts/test-all.sh             # Run tests before commit
git add . && git commit -m "feat: add new feature"

# Pre-push checks
./scripts/build-all.sh            # Ensure everything builds
```

### CI/CD Simulation

```bash
# Simulate CI pipeline locally
./scripts/cleanup.sh --builds     # Clean state
./scripts/setup-dev.sh           # Fresh environment
./scripts/test-all.sh            # Run all tests
./scripts/build-all.sh           # Build for deployment
```

### Troubleshooting

```bash
# Check what's wrong
./scripts/status.sh

# Clean everything and start fresh
./scripts/cleanup.sh --all
./scripts/setup-dev.sh

# Reset Docker only
./scripts/cleanup.sh --docker
cd docker && docker-compose up -d
```

### Performance Optimization

```bash
# Clean caches to free space
./scripts/cleanup.sh --deps

# Monitor project size
./scripts/status.sh | grep "Project size"

# Rebuild optimized images
./scripts/build-all.sh
```

## Script Features

### 🎨 Color-Coded Output
- 🔵 **Blue**: Information and progress
- 🟢 **Green**: Success and positive status
- 🟡 **Yellow**: Warnings and recommendations
- 🔴 **Red**: Errors and failures

### 🔒 Safety Features
- **Confirmation prompts** for destructive operations
- **Prerequisite checking** before running tasks
- **Graceful error handling** with helpful messages
- **Rollback capabilities** for failed operations

### 📊 Detailed Reporting
- **Progress indicators** for long-running tasks
- **Success/failure summaries** for all operations
- **Performance metrics** (build times, file sizes)
- **Actionable recommendations** based on current state

## Environment Variables

Scripts respect these environment variables:

```bash
# Skip confirmation prompts
export SKIP_PROMPTS=true

# Verbose output for debugging
export DEBUG=true

# Custom Docker Compose file
export COMPOSE_FILE=docker/docker-compose.dev.yml

# Custom test settings
export TEST_TIMEOUT=300
export MIN_COVERAGE=80
```

## Integration with IDEs

### VS Code Tasks
Add to `.vscode/tasks.json`:
```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Setup Development",
      "type": "shell",
      "command": "./scripts/setup-dev.sh",
      "group": "build"
    },
    {
      "label": "Run All Tests",
      "type": "shell", 
      "command": "./scripts/test-all.sh",
      "group": "test"
    },
    {
      "label": "Build All",
      "type": "shell",
      "command": "./scripts/build-all.sh", 
      "group": "build"
    }
  ]
}
```

### IntelliJ IDEA
Create run configurations for each script in the Run/Debug Configurations.

## Troubleshooting Scripts

### Common Issues

#### Permission Denied
```bash
chmod +x scripts/*.sh
```

#### Docker Issues
```bash
# Reset Docker completely
./scripts/cleanup.sh --docker
docker system prune -a
./scripts/setup-dev.sh
```

#### Port Conflicts
```bash
# Check what's using ports
lsof -i :5432 -i :6379 -i :8080 -i :3000

# Kill conflicting processes
sudo kill -9 <PID>
```

#### Gradle Issues
```bash
# Clean Gradle completely
./scripts/cleanup.sh --deps
cd backend && ./gradlew --stop
./scripts/setup-dev.sh
```

#### Node.js Issues
```bash
# Reset Node.js environment
./scripts/cleanup.sh --deps
nvm install 18  # if using nvm
npm cache clean --force
./scripts/setup-dev.sh
```

### Script Debugging

Enable debug mode:
```bash
export DEBUG=true
./scripts/setup-dev.sh
```

Run scripts with bash debugging:
```bash
bash -x ./scripts/setup-dev.sh
```

## Contributing to Scripts

### Adding New Scripts

1. Follow naming convention: `verb-noun.sh`
2. Include help text and usage examples
3. Use consistent color coding
4. Add error handling and validation
5. Update this README

### Script Template

```bash
#!/bin/bash

# Financial Dashboard - Script Description
# Usage: ./script-name.sh [options]

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Help function
show_help() {
    echo "Usage: $0 [options]"
    echo "Description of what this script does"
    echo ""
    echo "Options:"
    echo "  --help    Show this help"
    exit 0
}

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --help)
            show_help
            ;;
        *)
            echo -e "${RED}Unknown option: $1${NC}"
            exit 1
            ;;
    esac
done

# Main script logic here
echo -e "${BLUE}🚀 Script starting...${NC}"

# Success message
echo -e "${GREEN}✅ Script completed successfully!${NC}"
```

## Best Practices

### For Developers
1. Run `./scripts/status.sh` daily to monitor project health
2. Use `./scripts/test-all.sh` before committing changes
3. Clean up regularly with `./scripts/cleanup.sh --builds`
4. Keep scripts updated with new requirements

### For CI/CD
1. Use scripts in GitHub Actions for consistency
2. Cache dependencies between script runs
3. Run scripts with error propagation (`set -e`)
4. Generate artifacts for debugging failures

### For Production
1. Never run development scripts in production
2. Use separate production deployment scripts
3. Always backup before running cleanup scripts
4. Monitor script execution with logging

---

*These scripts are designed to make development easier and more consistent. If you encounter any issues, check the troubleshooting section or contact the development team.*
