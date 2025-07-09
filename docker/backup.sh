#!/bin/bash

# Financial Dashboard - Database Backup Script

set -e

BACKUP_DIR="/tmp/dashboard-backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="financial_dashboard_backup_${DATE}.sql"

echo "📦 Creating database backup..."

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Create database backup
docker-compose exec -T postgres pg_dump -U dashboard_user -d financial_dashboard > "$BACKUP_DIR/$BACKUP_FILE"

# Compress backup
gzip "$BACKUP_DIR/$BACKUP_FILE"

echo "✅ Backup created: $BACKUP_DIR/${BACKUP_FILE}.gz"

# Clean up old backups (keep last 7 days)
find "$BACKUP_DIR" -name "financial_dashboard_backup_*.sql.gz" -mtime +7 -delete

echo "🧹 Old backups cleaned up"
