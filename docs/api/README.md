# API Documentation

## Overview

The Financial Dashboard API provides secure, RESTful endpoints for managing personal and family financial data. All endpoints return JSON responses and follow consistent patterns for authentication, error handling, and data formatting.

## Base URL
- **Development**: `http://localhost:8080/api/v1`
- **Production**: TBD

## Authentication

All protected endpoints require JWT token in the Authorization header:
```http
Authorization: Bearer <jwt-token>
```

### Token Lifecycle
- **Expiration**: 24 hours
- **Refresh**: Use `/auth/refresh` endpoint
- **Revocation**: Logout invalidates the token

## Response Format

### Success Response
```json
{
  "data": { ... },
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "version": "v1"
  }
}
```

### Error Response
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": ["Email is required", "Password must be at least 8 characters"]
  },
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "version": "v1"
  }
}
```

## API Endpoints

### Authentication Service

#### Register User
```http
POST /auth/register
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123",
  "firstName": "John",
  "lastName": "Doe"
}
```

**Response (201 Created):**
```json
{
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIs...",
    "user": {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "email": "user@example.com",
      "firstName": "John",
      "lastName": "Doe",
      "isEmailVerified": false
    },
    "accounts": [
      {
        "id": "123e4567-e89b-12d3-a456-426614174001",
        "name": "John's Account",
        "type": "PERSONAL",
        "role": "OWNER"
      }
    ]
  }
}
```

#### Login User
```http
POST /auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response (200 OK):**
```json
{
  "data": {
    "token": "eyJhbGciOiJIUzI1NiIs...",
    "user": {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "email": "user@example.com",
      "firstName": "John",
      "lastName": "Doe"
    },
    "accounts": [...]
  }
}
```

#### Logout User
```http
POST /auth/logout
Authorization: Bearer <token>
```

**Response (200 OK):**
```json
{
  "data": {
    "message": "Successfully logged out"
  }
}
```

#### Refresh Token
```http
POST /auth/refresh
Authorization: Bearer <token>
```

### User Management

#### Get User Profile
```http
GET /users/profile
Authorization: Bearer <token>
```

#### Update User Profile
```http
PUT /users/profile
Authorization: Bearer <token>
Content-Type: application/json

{
  "firstName": "John",
  "lastName": "Doe"
}
```

### Account Management

#### Get User Accounts
```http
GET /accounts
Authorization: Bearer <token>
```

**Response (200 OK):**
```json
{
  "data": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174001",
      "name": "Family Account",
      "type": "FAMILY",
      "role": "OWNER",
      "memberCount": 3,
      "createdAt": "2024-01-01T00:00:00Z"
    }
  ]
}
```

#### Create New Account
```http
POST /accounts
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Family Account",
  "type": "FAMILY"
}
```

#### Invite User to Account
```http
POST /accounts/{accountId}/invite
Authorization: Bearer <token>
Content-Type: application/json

{
  "email": "family@example.com",
  "role": "EDITOR"
}
```

#### Accept Account Invitation
```http
POST /accounts/{accountId}/accept-invite
Authorization: Bearer <token>
Content-Type: application/json

{
  "invitationToken": "inv_123456789"
}
```

### Document Service

#### Upload Document
```http
POST /documents/upload
Authorization: Bearer <token>
Content-Type: multipart/form-data

accountId: 123e4567-e89b-12d3-a456-426614174001
category: BANK_STATEMENT
tags: INCOME,QUARTERLY
file: <binary-data>
```

**Response (201 Created):**
```json
{
  "data": {
    "id": "doc_123456789",
    "filename": "bank-statement-q1-2024.pdf",
    "category": "BANK_STATEMENT",
    "tags": ["INCOME", "QUARTERLY"],
    "fileSize": 1048576,
    "uploadedAt": "2024-01-15T10:30:00Z",
    "downloadUrl": "https://api.example.com/documents/doc_123456789/download"
  }
}
```

#### List Documents
```http
GET /documents?accountId={accountId}&category={category}&limit=20&offset=0
Authorization: Bearer <token>
```

**Query Parameters:**
- `accountId` (required): Account UUID
- `category` (optional): Document category filter
- `tags` (optional): Comma-separated tags
- `limit` (optional): Number of results (default: 20, max: 100)
- `offset` (optional): Pagination offset (default: 0)

#### Get Document Details
```http
GET /documents/{documentId}
Authorization: Bearer <token>
```

#### Download Document
```http
GET /documents/{documentId}/download
Authorization: Bearer <token>
```

**Response**: Binary file with appropriate Content-Type header

#### Update Document Metadata
```http
PUT /documents/{documentId}
Authorization: Bearer <token>
Content-Type: application/json

{
  "category": "TAX_DOCUMENT",
  "tags": ["FORM_106", "ANNUAL"]
}
```

#### Delete Document
```http
DELETE /documents/{documentId}
Authorization: Bearer <token>
```

### Dashboard Service

#### Get Dashboard Summary
```http
GET /dashboard/summary?accountId={accountId}&currency=USD
Authorization: Bearer <token>
```

**Query Parameters:**
- `accountId` (required): Account UUID
- `currency` (optional): USD or NIS (default: USD)

**Response (200 OK):**
```json
{
  "data": {
    "netWorth": {
      "currentValue": {
        "amount": 847250.00,
        "currency": "USD"
      },
      "previousValue": {
        "amount": 834800.00,
        "currency": "USD"
      },
      "change": {
        "amount": 12450.00,
        "currency": "USD"
      },
      "changePercentage": 1.49,
      "period": "MONTH"
    },
    "yearToDateIncome": {
      "amount": 185400.00,
      "currency": "USD",
      "changeVsPreviousYear": 15.2
    },
    "taxEstimate": {
      "estimatedAmount": {
        "amount": 52000.00,
        "currency": "USD"
      },
      "minimumAmount": {
        "amount": 48000.00,
        "currency": "USD"
      },
      "maximumAmount": {
        "amount": 56000.00,
        "currency": "USD"
      },
      "year": 2024
    },
    "assetDistribution": [
      {
        "category": "RSU_STOCKS",
        "value": {
          "amount": 385000.00,
          "currency": "USD"
        },
        "percentage": 45.4
      },
      {
        "category": "REAL_ESTATE",
        "value": {
          "amount": 285000.00,
          "currency": "USD"
        },
        "percentage": 33.6
      }
    ],
    "recentEvents": [
      {
        "id": "evt_123456",
        "type": "RSU_VESTING",
        "description": "150 shares vested",
        "amount": {
          "amount": 18750.00,
          "currency": "USD"
        },
        "date": "2024-01-10T00:00:00Z"
      }
    ],
    "alerts": [
      {
        "id": "alert_123456",
        "type": "FORM_106_APPROVAL",
        "title": "Form 106 Received",
        "description": "New tax form from employer requires approval",
        "priority": "HIGH",
        "dueDate": "2024-01-31T23:59:59Z",
        "actions": ["APPROVE", "REJECT"]
      }
    ],
    "lastUpdated": "2024-01-15T10:30:00Z"
  }
}
```

#### Refresh Dashboard Data
```http
POST /dashboard/refresh
Authorization: Bearer <token>
Content-Type: application/json

{
  "accountId": "123e4567-e89b-12d3-a456-426614174001"
}
```

### Currency Service

#### Get Exchange Rates
```http
GET /currency/rates?from=USD&to=NIS
Authorization: Bearer <token>
```

**Response (200 OK):**
```json
{
  "data": {
    "from": "USD",
    "to": "NIS",
    "rate": 3.65,
    "lastUpdated": "2024-01-15T10:00:00Z"
  }
}
```

## Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `VALIDATION_ERROR` | 400 | Request validation failed |
| `UNAUTHORIZED` | 401 | Invalid or missing authentication |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `NOT_FOUND` | 404 | Resource not found |
| `CONFLICT` | 409 | Resource already exists |
| `RATE_LIMITED` | 429 | Too many requests |
| `INTERNAL_ERROR` | 500 | Server error |

## Rate Limiting

- **Authentication endpoints**: 5 requests per minute per IP
- **File upload endpoints**: 10 uploads per hour per user
- **Dashboard endpoints**: 100 requests per minute per user
- **Other endpoints**: 1000 requests per hour per user

## Data Types

### Enums

#### AccountType
- `PERSONAL` - Individual account
- `FAMILY` - Shared family account
- `BUSINESS` - Business account

#### AccountRole
- `OWNER` - Full permissions, can delete account
- `ADMIN` - Can manage users and data
- `EDITOR` - Can modify data
- `VIEWER` - Read-only access

#### DocumentCategory
- `BANK_STATEMENT` - Bank account statements
- `TAX_DOCUMENT` - Tax forms and documents
- `INVESTMENT_STATEMENT` - Investment account statements
- `RSU_DOCUMENT` - RSU grants and vesting documents
- `REAL_ESTATE_DOCUMENT` - Property documents
- `CRYPTO_STATEMENT` - Cryptocurrency statements
- `RECEIPT` - Purchase receipts
- `OTHER` - Miscellaneous documents

#### DocumentTag
- `INCOME` - Income-related document
- `EXPENSE` - Expense-related document
- `TAX_DEDUCTIBLE` - Tax-deductible expense
- `FORM_106` - Israeli tax form 106
- `QUARTERLY` - Quarterly document
- `ANNUAL` - Annual document

#### Currency
- `USD` - US Dollar
- `NIS` - Israeli Shekel

### Common Data Structures

#### MoneyAmount
```json
{
  "amount": 1000.50,
  "currency": "USD"
}
```

#### User
```json
{
  "id": "uuid",
  "email": "string",
  "firstName": "string",
  "lastName": "string",
  "isEmailVerified": "boolean",
  "createdAt": "datetime",
  "updatedAt": "datetime"
}
```

#### Account
```json
{
  "id": "uuid",
  "name": "string",
  "type": "AccountType",
  "createdAt": "datetime"
}
```

## Testing the API

### Using curl

#### Register a new user:
```bash
curl -X POST http://localhost:8080/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "password123",
    "firstName": "Test",
    "lastName": "User"
  }'
```

#### Login:
```bash
curl -X POST http://localhost:8080/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "password123"
  }'
```

#### Get dashboard (replace TOKEN with actual JWT):
```bash
curl -X GET "http://localhost:8080/api/v1/dashboard/summary?accountId=YOUR_ACCOUNT_ID&currency=USD" \
  -H "Authorization: Bearer TOKEN"
```

### Using Postman

1. Import the API collection (docs/api/postman-collection.json)
2. Set environment variables:
   - `base_url`: http://localhost:8080/api/v1
   - `token`: Your JWT token after login
3. Use the pre-configured requests

## Versioning

- **Current Version**: v1
- **Version Strategy**: URL path versioning (`/api/v1/`, `/api/v2/`)
- **Backward Compatibility**: v1 will be maintained for at least 12 months after v2 release
- **Breaking Changes**: Only introduced in new major versions

## Security Considerations

### API Security
- All requests over HTTPS in production
- JWT tokens expire after 24 hours
- Rate limiting prevents abuse
- Input validation on all endpoints
- SQL injection prevention via JPA

### File Upload Security
- File type validation (whitelist)
- File size limits (50MB max)
- Virus scanning (production)
- Isolated storage per account

## Response Times

Expected response times for different endpoint types:

- **Authentication**: < 200ms
- **Dashboard summary**: < 500ms
- **Document list**: < 300ms
- **File upload**: < 5s (depends on file size)
- **File download**: < 2s (depends on file size)

## Development Tools

### API Documentation
- **Swagger UI**: http://localhost:8080/swagger-ui.html
- **OpenAPI Spec**: http://localhost:8080/v3/api-docs

### Monitoring
- **Health Check**: http://localhost:8080/actuator/health
- **Metrics**: http://localhost:8080/actuator/metrics
- **Info**: http://localhost:8080/actuator/info

## Support

For API questions or issues:
1. Check this documentation
2. Review the OpenAPI specification
3. Test with the provided examples
4. Contact the development team

---

*This API documentation is automatically updated with each release. Last updated: Phase 1 implementation.*
