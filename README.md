# Financial Dashboard

A comprehensive financial management system designed for Israeli tech professionals, featuring multi-user account support, document management, and intelligent financial insights.

## 🏗️ Architecture

- **Backend**: Kotlin + Spring Boot microservices
- **Frontend**: React + TypeScript + Vite
- **Database**: PostgreSQL with Redis caching
- **Storage**: MinIO (S3-compatible)
- **Deployment**: Docker + Docker Compose

## 🎯 Features

### Phase 1 (Foundation)
- ✅ Multi-user authentication and account management
- ✅ Secure document upload and storage
- ✅ Financial dashboard with currency support (NIS/USD)
- ✅ Israeli tax compliance (Form 106 support)

### Future Phases
- Stock and RSU portfolio tracking
- Bank transaction analysis
- Real estate management
- Cryptocurrency tracking
- Advanced tax calculations

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- Java 17+ (for backend development)
- Node.js 18+ (for frontend development)

### Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/israelberko/financial-dashboard.git
   cd financial-dashboard
   ```

2. **Start development environment**
   ```bash
   cd docker
   docker-compose up -d
   ```

3. **Backend development**
   ```bash
   cd backend
   ./gradlew bootRun
   ```

4. **Frontend development**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## 📚 Documentation

- [Architecture Overview](docs/architecture/system-overview.md)
- [API Documentation](docs/api/README.md)
- [Development Guide](docs/development/setup-guide.md)
- [User Guide](docs/user/user-guide.md)

## 🏗️ Project Structure

```
financial-dashboard/
├── backend/                 # Kotlin + Spring Boot services
│   ├── src/main/kotlin/
│   │   └── com/financialdashboard/
│   │       ├── auth/        # User Management Service
│   │       ├── documents/   # Document Service
│   │       └── dashboard/   # Dashboard Aggregator Service
│   └── src/main/resources/
├── frontend/                # React + TypeScript application
├── docker/                  # Docker Compose for development
├── docs/                    # Comprehensive documentation
└── scripts/                 # Setup and utility scripts
```

## 🤝 Contributing

This is a private project. For development guidelines, see [Development Guide](docs/development/setup-guide.md).

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🌍 Israeli Market Focus

This application is specifically designed for Israeli tech professionals with:
- **Currency Support**: Primary NIS, secondary USD with real-time conversion
- **Tax Compliance**: Israeli tax law integration including Form 106 processing
- **Local Banking**: Preparation for Israeli bank integrations
- **Hebrew Support**: UI ready for Hebrew language (Phase 2)
