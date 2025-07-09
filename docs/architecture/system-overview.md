# System Architecture Overview

## High-Level Architecture

### Microservices Design
```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   React App     │    │   API Gateway   │    │  User Mgmt      │
│   (Frontend)    │◄──►│   (Spring Boot) │◄──►│   Service       │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   Document      │    │   Dashboard     │
                       │   Service       │    │   Aggregator    │
                       └─────────────────┘    └─────────────────┘
                                │                       │
                                ▼                       ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   PostgreSQL    │    │   Redis Cache   │
                       │   Database      │    │                 │
                       └─────────────────┘    └─────────────────┘
```

## Phase 1 Services

### 1. User Management Service (`auth/`)
**Responsibilities:**
- User registration and authentication
- Multi-user account management (families, couples)
- Role-based access control (Owner, Admin, Editor, Viewer)
- JWT token management and session handling

**Key Features:**
- Email verification workflow
- Password reset functionality
- Account invitation system
- Role-based permissions

**Database Tables:**
- `users` - User profiles and authentication
- `accounts` - Shared financial accounts
- `user_accounts` - User-account relationships with roles

### 2. Document Service (`documents/`)
**Responsibilities:**
- Secure file upload and storage
- Document categorization and tagging
- Basic OCR for text extraction
- MinIO integration for S3-compatible storage

**Key Features:**
- Support for PDF, CSV, Excel, images
- Automatic document categorization
- Secure file sharing with accountants
- OCR processing for searchable content

**Document Categories:**
- Bank statements
- Tax documents (Form 106, 1099, etc.)
- Investment statements
- RSU documentation
- Real estate documents
- Receipts and invoices

### 3. Dashboard Aggregator Service (`dashboard/`)
**Responsibilities:**
- Financial data aggregation from all services
- Currency conversion (NIS ⟷ USD)
- Mock data generation for Phase 1
- Caching strategy with Redis

**Key Features:**
- Real-time dashboard summaries
- Multi-currency support
- Asset distribution calculations
- Financial event timeline
- Action center for user notifications

## Technology Stack

### Backend Stack
- **Language**: Kotlin 1.9+
- **Framework**: Spring Boot 3.2+ with WebFlux
- **Security**: Spring Security + JWT
- **Database**: PostgreSQL 15+ with Hibernate
- **Cache**: Redis with Spring Cache (Phase 2)
- **Storage**: MinIO (S3-compatible)
- **Build**: Gradle with Kotlin DSL
- **Testing**: JUnit 5 + MockK + TestContainers

### Frontend Stack
- **Framework**: React 18+ with TypeScript
- **Build Tool**: Vite
- **Styling**: TailwindCSS + Headless UI
- **State Management**: Zustand (global) + React Query (server)
- **Testing**: Vitest + React Testing Library

### Infrastructure Stack
- **Containers**: Docker + Docker Compose
- **CI/CD**: GitHub Actions
- **Monitoring**: Spring Boot Actuator
- **API Docs**: SpringDoc OpenAPI 3

## Data Architecture

### Multi-Tenant Design
```
User 1 ────────┐
               ├──► Account A ────► Documents, Transactions, etc.
User 2 ────────┘

User 3 ────────► Account B ────► Documents, Transactions, etc.
```

**Account-Based Isolation:**
- All financial data belongs to an account
- Users can belong to multiple accounts with different roles
- Data access controlled by user-account relationships

### Database Schema (High Level)
```sql
-- Core entities
users (id, email, password_hash, first_name, last_name)
accounts (id, name, type, created_at)
user_accounts (user_id, account_id, role, joined_at)

-- Document management
documents (id, account_id, filename, category, tags, storage_key)

-- Future: Financial data
transactions (id, account_id, amount, currency, category, date)
assets (id, account_id, type, value, currency, last_updated)
```

## Security Architecture

### Authentication Flow
1. User registers with email/password
2. Email verification required
3. JWT token issued upon successful login
4. Token used for all API requests
5. Role-based access control per account

### Data Protection
- All sensitive data encrypted at rest
- TLS 1.3 for data in transit
- MinIO bucket policies for file access
- Input validation and sanitization
- SQL injection prevention via JPA

### Multi-User Security
- Account-based data isolation
- Role hierarchy: Owner > Admin > Editor > Viewer
- Invitation-only account access
- Audit trails for sensitive operations

## Deployment Architecture

### Development Environment
```
Docker Compose:
├── PostgreSQL (port 5432)
├── Redis (port 6379)
├── MinIO (ports 9000, 9001)
├── Backend (port 8080)
└── Frontend (port 3000)
```

### Production Considerations
- **Cloud Agnostic**: Can deploy to any cloud provider
- **Containerized**: All services in Docker containers
- **Scalable**: Stateless services for horizontal scaling
- **Monitoring**: Health checks and metrics collection

## Israeli Market Adaptations

### Currency Support
- Primary currency: Israeli Shekel (₪ NIS)
- Secondary currency: US Dollar ($ USD)
- Real-time exchange rate integration
- Historical rate tracking for tax reporting

### Tax Compliance
- Israeli tax law integration
- Form 106 processing and approval workflow
- Multi-source income aggregation
- Deductible expense tracking
- Tax deadline management and reminders

### Local Banking Preparation
- Schema ready for Israeli bank integrations
- Transaction categorization for local patterns
- Support for Israeli account number formats
- Preparation for Open Banking APIs

## Performance Targets

### Phase 1 Goals
- **Dashboard Load**: < 2 seconds
- **API Response**: < 500ms
- **File Upload**: Up to 50MB files
- **Concurrent Users**: 100+ users

### Scalability Strategy
- **Horizontal Scaling**: Stateless microservices
- **Database**: Read replicas for queries
- **Caching**: Redis for frequent data
- **CDN**: Static asset delivery optimization

## Future Architecture Evolution

### Phase 2+ Services
- **Stock Service**: Investment portfolio tracking
- **RSU Service**: RSU management and tax planning
- **Bank Service**: Transaction analysis
- **Real Estate Service**: Property management
- **Crypto Service**: Cryptocurrency tracking
- **Tax Service**: Advanced Israeli tax calculations
- **Notification Service**: Alerts and reminders

### Integration Roadmap
- Israeli bank APIs (when available)
- TASE (Tel Aviv Stock Exchange) data
- Government tax API integration
- Accounting software connectors
- Mobile app development
