#!/bin/bash

# Financial Dashboard - Development Environment Shutdown

echo "🛑 Stopping Financial Dashboard Development Environment"

# Stop all services
docker-compose down

echo "✅ All services stopped"
echo ""
echo "💡 To remove all data volumes (CAUTION - this deletes all data):"
echo "   docker-compose down -v"
