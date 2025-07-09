# GitHub Workflows Documentation

This directory contains all CI/CD workflows for the Financial Dashboard project.

## Workflows Overview

### 🔧 Continuous Integration

#### Backend CI (`backend-ci.yml`)
- **Triggers**: Push/PR to main/develop with backend changes
- **Jobs**:
  - **Test**: Run unit and integration tests with PostgreSQL/Redis
  - **Code Quality**: Detekt static analysis and Ktlint formatting
  - **Build**: Create JAR artifacts and Docker images
  - **Security Scan**: Trivy vulnerability scanning

#### Frontend CI (`frontend-ci.yml`)
- **Triggers**: Push/PR to main/develop with frontend changes
- **Jobs**:
  - **Test**: TypeScript checking, linting, and unit tests
  - **Build**: Production build and Docker image creation
  - **Lighthouse**: Performance testing (PR only)
  - **Security Scan**: npm audit and Snyk scanning

### 🚀 Deployment

#### Deploy (`deploy.yml`)
- **Triggers**: Push to main, manual workflow dispatch
- **Jobs**:
  - **Build and Push**: Create and publish Docker images to GHCR
  - **Deploy Staging**: Automatic deployment to staging environment
  - **Deploy Production**: Manual deployment to production
  - **Rollback**: Automatic rollback on failure

#### Release (`release.yml`)
- **Triggers**: Git tags matching `v*`
- **Jobs**:
  - **Create Release**: Generate changelog and GitHub release
  - **Build Artifacts**: Create release packages
  - **Docker Release**: Publish release images
  - **Notify**: Send notifications about release status

### 🔍 Quality Assurance

#### Pull Request (`pull-request.yml`)
- **Triggers**: PR opened/updated
- **Jobs**:
  - **Validate**: Check PR title and commit message format
  - **Size Check**: Monitor bundle size changes
  - **Auto Merge**: Automatic merge for Dependabot PRs

#### Dependency Update (`dependency-update.yml`)
- **Triggers**: Weekly schedule, manual dispatch
- **Jobs**:
  - **Backend Updates**: Gradle and dependency updates
  - **Frontend Updates**: npm dependency updates

## Configuration

### Secrets Required

#### Repository Secrets
- `SNYK_TOKEN`: Snyk security scanning token
- `CODECOV_TOKEN`: Code coverage reporting token

#### Environment Secrets (per environment)

**Staging:**
- `STAGING_SERVER_HOST`: Staging server hostname
- `STAGING_DEPLOY_KEY`: SSH key for staging deployment

**Production:**
- `PRODUCTION_SERVER_HOST`: Production server hostname
- `PRODUCTION_DEPLOY_KEY`: SSH key for production deployment
- `SLACK_WEBHOOK_URL`: Slack notifications webhook

### Environment Protection Rules

#### Staging
- No protection rules (automatic deployment)
- Required reviewers: 0
- Deployment branches: main only

#### Production
- Required reviewers: 2
- Deployment branches: main only
- Wait timer: 5 minutes
- Prevent self-review: enabled

## Workflow Features

### 🔄 Automatic Actions

1. **Code Quality Enforcement**
   - Detekt and Ktlint for backend
   - ESLint and Prettier for frontend
   - Automatic formatting in PRs

2. **Security Scanning**
   - Vulnerability scanning with Trivy
   - Dependency audit with npm and Snyk
   - SARIF upload to GitHub Security tab

3. **Performance Monitoring**
   - Lighthouse CI for frontend performance
   - Bundle size tracking and limits
   - Memory and CPU usage monitoring

4. **Dependency Management**
   - Weekly automated dependency updates
   - Security vulnerability notifications
   - Automatic Dependabot PR merging

### 📊 Quality Gates

#### Before Merge
- ✅ All tests must pass
- ✅ Code quality checks must pass
- ✅ Security scans must pass
- ✅ Bundle size within limits
- ✅ Valid commit message format

#### Before Deployment
- ✅ All CI checks pass
- ✅ Required approvals received
- ✅ Health checks successful
- ✅ Database migrations completed

### 🚨 Failure Handling

#### Automatic Rollback
- Triggered on health check failures
- Database rollback (if applicable)
- Notification to team channels
- Incident logging

#### Manual Intervention
- Production deployment failures
- Security scan failures
- Database migration issues
- Performance degradation

## Usage Examples

### Triggering Deployments

#### Staging Deployment
```bash
# Automatic on push to main
git push origin main
```

#### Production Deployment
```bash
# Manual trigger via GitHub UI
# Go to Actions → Deploy → Run workflow
# Select "production" environment
```

### Creating Releases

```bash
# Create and push a tag
git tag -a v1.0.0 -m "Release version 1.0.0"
git push origin v1.0.0

# This automatically triggers the release workflow
```

### Emergency Procedures

#### Hotfix Deployment
```bash
# Create hotfix branch
git checkout -b hotfix/critical-bug main

# Make fixes and test
git commit -m "fix: critical security vulnerability"

# Push and create PR
git push origin hotfix/critical-bug

# After merge, tag for immediate release
git tag -a v1.0.1 -m "Hotfix release 1.0.1"
git push origin v1.0.1
```

#### Manual Rollback
```bash
# Via GitHub UI
# Go to Actions → Deploy → Previous successful deployment
# Click "Re-run all jobs"
```

## Monitoring and Observability

### Workflow Metrics
- Build success rate
- Deployment frequency
- Lead time for changes
- Mean time to recovery

### Notifications
- Slack integration for failures
- Email alerts for security issues
- Dashboard for deployment status
- PagerDuty integration (production)

## Troubleshooting

### Common Issues

#### Test Failures
```bash
# Run tests locally
cd backend && ./gradlew test
cd frontend && npm run test

# Check test database connection
docker-compose up postgres
```

#### Deployment Failures
- Check environment secrets
- Verify server connectivity
- Review deployment logs
- Validate configuration files

#### Security Scan Failures
- Review vulnerability reports
- Update dependencies
- Check for hardcoded secrets
- Validate Docker base images

### Debug Commands

```bash
# Local workflow simulation
act -j test

# Check workflow syntax
actionlint .github/workflows/*.yml

# Validate Docker builds
docker build -f docker/Dockerfile.backend .
docker build -f docker/Dockerfile.frontend .
```

## Best Practices

### Workflow Optimization
1. Use caching for dependencies
2. Parallelize independent jobs
3. Fail fast on critical errors
4. Use appropriate timeouts

### Security
1. Minimize secret exposure
2. Use OIDC for cloud access
3. Scan all dependencies
4. Validate external inputs

### Maintenance
1. Regular workflow updates
2. Monitor performance metrics
3. Review and optimize caches
4. Update runner images

---

*For questions about workflows, check the GitHub Actions documentation or contact the DevOps team.*
