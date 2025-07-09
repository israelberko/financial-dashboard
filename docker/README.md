# Docker Setup for Financial Dashboard

This directory contains all Docker-related configuration for the Financial Dashboard application.

## Files Overview

### Compose Files
- `docker-compose.yml` - Development environment
- `docker-compose.prod.yml` - Production environment

### Dockerfiles
- `Dockerfile.backend` - Kotlin Spring Boot application
- `Dockerfile.frontend` - React application with Nginx

### Configuration
- `nginx/` - Nginx configuration files
- `init-scripts/` - Database initialization scripts
- `postgres-prod.conf` - PostgreSQL production configuration
- `redis-prod.conf` - Redis production configuration

### Scripts
- `dev-start.sh` - Start development environment
- `dev-stop.sh` - Stop development environment
- `prod-deploy.sh` - Production deployment
- `backup.sh` - Database backup utility

## Quick Start

### Development
```bash
# Start infrastructure only
./dev-start.sh

# Start with application (when code is ready)
docker-compose --profile full-stack up -d
```

### Production
```bash
# Copy and configure environment
cp .env.example .env
# Edit .env with your values

# Deploy to production
./prod-deploy.sh
```

## Service Ports

### Development
- PostgreSQL: 5432
- Redis: 6379
- MinIO API: 9000
- MinIO Console: 9001
- Backend: 8080
- Frontend: 3000

### Production
- HTTP: 80
- HTTPS: 443
- All other services are internal

## Environment Variables

See `.env.example` for all required environment variables.

## Monitoring

### Health Checks
```bash
# Application health
curl http://localhost/health

# Database health
docker-compose exec postgres pg_isready -U dashboard_user

# Redis health
docker-compose exec redis redis-cli ping
```

### Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f postgres
docker-compose logs -f backend
```

## Backup and Recovery

### Create Backup
```bash
./backup.sh
```

### Restore Backup
```bash
# Stop application
docker-compose down

# Restore database
gunzip -c /path/to/backup.sql.gz | docker-compose exec -T postgres psql -U dashboard_user -d financial_dashboard

# Restart
docker-compose up -d
```

## Troubleshooting

### Common Issues

**Port conflicts:**
```bash
# Check what's using ports
lsof -i :5432
lsof -i :8080

# Kill processes if needed
sudo kill -9 <PID>
```

**Permission issues:**
```bash
# Fix Docker permissions
sudo chown -R $USER:$USER .
```

**Database connection issues:**
```bash
# Reset database
docker-compose down -v
docker-compose up -d postgres
```

**Out of disk space:**
```bash
# Clean up Docker
docker system prune -a
docker volume prune
```

### Performance Tuning

**PostgreSQL:**
- Adjust `postgres-prod.conf` based on available RAM
- Monitor slow queries in logs
- Consider read replicas for scaling

**Redis:**
- Adjust `maxmemory` in `redis-prod.conf`
- Monitor memory usage
- Use appropriate eviction policies

**Nginx:**
- Enable gzip compression
- Configure caching headers
- Add SSL termination

## Security Considerations

### Production Checklist
- [ ] Change all default passwords
- [ ] Configure SSL certificates
- [ ] Set up firewall rules
- [ ] Enable audit logging
- [ ] Configure backup encryption
- [ ] Set up monitoring alerts
- [ ] Review security headers
- [ ] Enable rate limiting

### Network Security
- All services run on internal network
- Only Nginx exposes ports externally
- Database and Redis not accessible from outside

### Data Security
- All data encrypted at rest
- SSL/TLS for data in transit
- Regular security updates
- Secrets management with Docker secrets
