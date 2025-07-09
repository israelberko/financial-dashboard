# Development Setup Guide

## Prerequisites

### Required Software
- **Java 17+** (OpenJDK recommended)
- **Node.js 18+** with npm
- **Docker** and Docker Compose
- **Git**
- **IDE**: IntelliJ IDEA (recommended) or VS Code

### Recommended Tools
- **Database Client**: DBeaver or DataGrip
- **API Client**: Postman or Insomnia
- **Container Management**: Docker Desktop

### System Requirements
- **RAM**: 8GB minimum, 16GB recommended
- **Storage**: 10GB free space for development
- **OS**: macOS, Windows 10+, or Linux

## Local Development Setup

### 1. Clone and Initial Setup

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/financial-dashboard.git
cd financial-dashboard

# Make scripts executable
chmod +x scripts/*.sh

# Start infrastructure services
cd docker
docker-compose up -d postgres redis minio

# Verify services are running
docker-compose ps
```

### 2. Backend Development Setup

```bash
cd backend

# Check Java version
java -version  # Should be 17+

# Build project (first time)
./gradlew build

# Run tests
./gradlew test

# Start application in development mode
./gradlew bootRun

# Application will be available at http://localhost:8080
# Swagger UI at http://localhost:8080/swagger-ui.html
```

#### Backend Development Tips
- **Hot Reload**: Use Spring Boot DevTools for automatic restarts
- **Database**: PostgreSQL runs on localhost:5432
- **Redis**: Available on localhost:6379
- **File Storage**: MinIO console at http://localhost:9001

### 3. Frontend Development Setup

```bash
cd frontend

# Check Node.js version
node --version  # Should be 18+

# Install dependencies
npm install

# Start development server
npm run dev

# Application will be available at http://localhost:3000
```

#### Frontend Development Tips
- **Hot Reload**: Vite provides instant updates
- **TypeScript**: Full type checking enabled
- **Linting**: ESLint configured for code quality
- **Testing**: Vitest for unit tests

## Development Workflow

### Daily Development Process

1. **Start Infrastructure**
   ```bash
   cd docker && docker-compose up -d
   ```

2. **Start Backend**
   ```bash
   cd backend && ./gradlew bootRun
   ```

3. **Start Frontend**
   ```bash
   cd frontend && npm run dev
   ```

4. **Development**
   - Make changes to code
   - Tests run automatically (frontend)
   - Backend restarts automatically with DevTools

5. **Testing**
   ```bash
   # Backend tests
   cd backend && ./gradlew test
   
   # Frontend tests
   cd frontend && npm run test
   ```

### Code Quality Standards

#### Backend (Kotlin)
- **Formatting**: Ktlint with standard rules
- **Static Analysis**: Detekt for code quality
- **Testing**: JUnit 5 + MockK
- **Coverage**: Minimum 80% test coverage

```bash
# Run quality checks
./gradlew detekt
./gradlew ktlintCheck

# Auto-format code
./gradlew ktlintFormat
```

#### Frontend (TypeScript)
- **Formatting**: Prettier with standard config
- **Linting**: ESLint with TypeScript rules
- **Testing**: Vitest + React Testing Library
- **Coverage**: Minimum 80% test coverage

```bash
# Run quality checks
npm run lint
npm run type-check

# Auto-format code
npm run format
```

### Git Workflow

#### Branch Strategy
- **main**: Production-ready code
- **develop**: Integration branch for features
- **feature/**: Feature development branches
- **hotfix/**: Critical production fixes

#### Commit Standards
Use conventional commits format:
```
type(scope): description

feat(auth): add multi-user account support
fix(dashboard): resolve currency conversion bug
docs(api): update authentication endpoints
test(documents): add file upload integration tests
```

#### Pull Request Process
1. Create feature branch from `develop`
2. Implement changes with tests
3. Run quality checks locally
4. Create Pull Request to `develop`
5. Code review and approval required
6. Merge after CI passes

### Database Management

#### Database Schema
- **Migrations**: Flyway handles schema changes
- **Location**: `backend/src/main/resources/db/migration/`
- **Naming**: `V{version}__{description}.sql`

#### Working with Migrations
```bash
# Check migration status
./gradlew flywayInfo

# Run pending migrations
./gradlew flywayMigrate

# Rollback (development only)
./gradlew flywayUndo
```

#### Example Migration
```sql
-- V1__Create_users_table.sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    is_email_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
```

### Testing Strategy

#### Backend Testing
```bash
# Unit tests
./gradlew test

# Integration tests
./gradlew integrationTest

# Test with coverage
./gradlew test jacocoTestReport
```

#### Frontend Testing
```bash
# Unit tests
npm run test

# Watch mode for development
npm run test:watch

# Coverage report
npm run test:coverage
```

#### Test Categories
- **Unit Tests**: Individual component/service testing
- **Integration Tests**: API endpoint testing with TestContainers
- **E2E Tests**: Full user journey testing (future)

### Environment Configuration

#### Backend Configuration
```yaml
# application-dev.yml
spring:
  datasource:
    url: jdbc:postgresql://localhost:5432/financial_dashboard_dev
  jpa:
    show-sql: true
  devtools:
    restart:
      enabled: true
```

#### Frontend Environment
```bash
# .env.development
VITE_API_URL=http://localhost:8080/api/v1
VITE_ENV=development
```

### API Development

#### Testing API Endpoints
```bash
# Health check
curl http://localhost:8080/actuator/health

# Register user
curl -X POST http://localhost:8080/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123","firstName":"Test","lastName":"User"}'

# Login
curl -X POST http://localhost:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"password123"}'
```

#### Swagger Documentation
- **URL**: http://localhost:8080/swagger-ui.html
- **API Spec**: http://localhost:8080/v3/api-docs
- **Updated**: Automatically with code changes

### File Storage Development

#### MinIO Setup
- **Console**: http://localhost:9001
- **Credentials**: minioadmin / minioadmin
- **Bucket**: financial-documents (auto-created)

#### File Upload Testing
```bash
# Upload document
curl -X POST http://localhost:8080/api/v1/documents/upload \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -F "accountId=YOUR_ACCOUNT_ID" \
  -F "category=BANK_STATEMENT" \
  -F "file=@test-document.pdf"
```

## Troubleshooting

### Common Issues

#### Port Conflicts
```bash
# Check what's using port 8080
lsof -i :8080

# Kill process if needed
kill -9 <PID>

# Or change port in application.yml
server:
  port: 8081
```

#### Database Connection Issues
```bash
# Reset database
docker-compose down
docker volume rm financial-dashboard_postgres_data
docker-compose up -d postgres

# Check database logs
docker-compose logs postgres
```

#### Gradle Issues
```bash
# Clean build
./gradlew clean build

# Clear gradle cache
rm -rf ~/.gradle/caches/

# Update gradle wrapper
./gradlew wrapper --gradle-version=8.4
```

#### Node.js Issues
```bash
# Clear npm cache
npm cache clean --force

# Delete node_modules and reinstall
rm -rf node_modules package-lock.json
npm install
```

### Docker Issues

#### Services Not Starting
```bash
# Check service status
docker-compose ps

# View logs
docker-compose logs postgres
docker-compose logs redis
docker-compose logs minio

# Restart specific service
docker-compose restart postgres
```

#### Storage Issues
```bash
# Clear all volumes (CAUTION: deletes data)
docker-compose down -v

# Restart with fresh data
docker-compose up -d
```

### Performance Issues

#### Backend Performance
```bash
# Enable JVM profiling
JAVA_OPTS="-XX:+FlightRecorder -XX:StartFlightRecording=duration=60s,filename=profile.jfr"

# Check memory usage
docker stats financial-dashboard-postgres
```

#### Frontend Performance
```bash
# Bundle analysis
npm run build:analyze

# Check bundle size
npm run build && ls -la dist/
```

## IDE Configuration

### IntelliJ IDEA (Recommended)

#### Required Plugins
- Kotlin
- Spring Boot
- Docker
- Database Tools

#### Configuration
1. **Import Project**: Open `backend/build.gradle.kts`
2. **SDK**: Set Project SDK to Java 17
3. **Code Style**: Import `ktlint` rules
4. **Run Configuration**: Create Spring Boot run configuration

#### Useful Settings
```
Settings > Build > Build Tools > Gradle
- Build and run using: Gradle
- Run tests using: Gradle

Settings > Editor > Code Style > Kotlin
- Import ktlint rules
```

### VS Code

#### Required Extensions
- Kotlin Language
- Spring Boot Extension Pack
- Docker
- PostgreSQL
- Thunder Client (API testing)

#### Settings
```json
{
  "kotlin.languageServer.enabled": true,
  "java.home": "/path/to/java17",
  "spring-boot.ls.java.home": "/path/to/java17"
}
```

## Deployment

### Local Production Build

#### Backend
```bash
cd backend
./gradlew build
java -jar build/libs/financial-dashboard-0.0.1-SNAPSHOT.jar
```

#### Frontend
```bash
cd frontend
npm run build
npm run preview
```

### Docker Build
```bash
# Build images
docker build -f docker/Dockerfile.backend -t financial-dashboard-backend .
docker build -f docker/Dockerfile.frontend -t financial-dashboard-frontend .

# Run with production compose
docker-compose -f docker/docker-compose.prod.yml up -d
```

## Monitoring and Debugging

### Application Monitoring
- **Health**: http://localhost:8080/actuator/health
- **Metrics**: http://localhost:8080/actuator/metrics
- **Info**: http://localhost:8080/actuator/info

### Database Monitoring
```bash
# Connect to database
docker exec -it financial-dashboard-postgres psql -U dashboard_user -d financial_dashboard

# Check table sizes
SELECT schemaname,tablename,pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) as size 
FROM pg_tables ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;
```

### Log Monitoring
```bash
# Backend logs
./gradlew bootRun

# Docker logs
docker-compose logs -f app

# Frontend logs
npm run dev
```

## Next Steps

After completing local setup:

1. **Implement Features**: Start with User Management Service
2. **Write Tests**: Add tests for each new feature
3. **Documentation**: Update API docs as you build
4. **Code Review**: Use pull requests for all changes
5. **Deploy**: Use staging environment for testing

## Getting Help

- **Documentation**: Check docs/ folder first
- **Issues**: Create GitHub issues for bugs
- **Questions**: Ask in team channels
- **API**: Use Swagger UI for endpoint testing

---

*Happy coding! 🚀*
