# Spendly API Documentation

**Version:** 1.0.0  
**Last Updated:** August 2, 2026  
**Base URL:** `https://api.spendly.com` (Production) | `http://localhost:5000` (Development)

## Table of Contents
- [Overview](#overview)
- [Authentication](#authentication)
- [Rate Limiting](#rate-limiting)
- [Error Handling](#error-handling)
- [API Endpoints](#api-endpoints)
- [Data Models](#data-models)
- [Pagination & Filtering](#pagination--filtering)
- [Versioning](#versioning)
- [Interactive Documentation](#interactive-documentation)

---

## Overview

The Spendly API provides programmatic access to expense tracking functionality. The API follows REST principles and returns JSON responses for programmatic clients, with HTML responses for browser-based requests.

**Key Features:**
- RESTful design with standard HTTP methods
- JWT-based authentication for API clients
- Session-based authentication for web clients
- Comprehensive error messages
- Rate limiting for abuse prevention
- CORS support for web applications

**Content Types:**
- Request: `application/json` or `application/x-www-form-urlencoded`
- Response: `application/json` or `text/html`

---

## Authentication

### Session-Based Authentication (Web)

Used for browser-based clients. After successful login, a secure session cookie is set.

```bash
# Login
curl -X POST http://localhost:5000/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "email=user@example.com&password=password123" \
  -c cookies.txt

# Subsequent requests use the cookie
curl http://localhost:5000/profile \
  -b cookies.txt
```

**Session Configuration:**
- Cookie name: `session`
- HTTPOnly: `true`
- Secure: `true` (production only)
- SameSite: `Lax`
- Max age: 3600 seconds (1 hour)

### JWT Authentication (API)

Used for programmatic clients. Include the JWT token in the `Authorization` header.

```bash
# Login to get token
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password123"
  }'

# Response
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "Bearer",
  "expires_in": 900
}

# Use token in subsequent requests
curl http://localhost:5000/api/expenses \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

**Token Lifetimes:**
- Access token: 15 minutes (900 seconds)
- Refresh token: 30 days (2,592,000 seconds)

### Refresh Token Flow

```bash
curl -X POST http://localhost:5000/api/auth/refresh \
  -H "Authorization: Bearer <refresh_token>"

# Response
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "expires_in": 900
}
```

---

## Rate Limiting

API requests are rate-limited to prevent abuse.

**Default Limits:**
- Global: 200 requests per day, 50 requests per hour
- Authentication: 10 requests per hour per IP
- Expense creation: 100 requests per hour per user

**Rate Limit Headers:**

```
X-RateLimit-Limit: 50
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1659449600
```

**Rate Limit Exceeded Response:**

```json
{
  "error": "rate_limit_exceeded",
  "message": "Too many requests. Please try again in 3600 seconds.",
  "retry_after": 3600
}
```

**HTTP Status:** `429 Too Many Requests`

---

## Error Handling

### Error Response Format

```json
{
  "error": "error_code",
  "message": "Human-readable error message",
  "details": {
    "field": "email",
    "reason": "Email is already registered"
  },
  "request_id": "req_abc123def456"
}
```

### Standard Error Codes

| HTTP Status | Error Code | Description |
|-------------|------------|-------------|
| 400 | `bad_request` | Invalid request parameters |
| 401 | `unauthorized` | Missing or invalid authentication |
| 403 | `forbidden` | Insufficient permissions |
| 404 | `not_found` | Resource does not exist |
| 409 | `conflict` | Resource conflict (e.g., duplicate email) |
| 422 | `validation_error` | Request validation failed |
| 429 | `rate_limit_exceeded` | Too many requests |
| 500 | `internal_error` | Server error |
| 503 | `service_unavailable` | Service temporarily unavailable |

### Validation Errors

```json
{
  "error": "validation_error",
  "message": "Request validation failed",
  "details": {
    "errors": [
      {
        "field": "amount",
        "message": "Amount must be greater than 0",
        "code": "invalid_value"
      },
      {
        "field": "date",
        "message": "Date cannot be in the future",
        "code": "invalid_date"
      }
    ]
  }
}
```

---

## API Endpoints

### Authentication Endpoints

#### Register User

Create a new user account.

```http
POST /register
Content-Type: application/x-www-form-urlencoded

name=John+Doe&email=john@example.com&password=password123
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| name | string | Yes | User's full name (min 2 characters) |
| email | string | Yes | Valid email address |
| password | string | Yes | Password (min 8 characters) |

**Success Response (200 OK):**

Redirects to `/` with session cookie set.

**Error Responses:**

```json
// 400 Bad Request - Missing field
{
  "error": "bad_request",
  "message": "Name is required"
}

// 400 Bad Request - Duplicate email
{
  "error": "conflict",
  "message": "An account with this email already exists"
}

// 400 Bad Request - Weak password
{
  "error": "validation_error",
  "message": "Password must be at least 8 characters"
}
```

**Example:**

```bash
curl -X POST http://localhost:5000/register \
  -d "name=Jane Smith" \
  -d "email=jane@example.com" \
  -d "password=SecurePass123!"
```

---

#### Login

Authenticate a user and create a session.

```http
POST /login
Content-Type: application/x-www-form-urlencoded

email=john@example.com&password=password123
```

**Parameters:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| email | string | Yes | User's email address |
| password | string | Yes | User's password |

**Success Response (302 Found):**

Redirects to `/profile` with session cookie set.

**Error Responses:**

```json
// 400 Bad Request - Missing credentials
{
  "error": "bad_request",
  "message": "Email and password are required"
}

// 401 Unauthorized - Invalid credentials
{
  "error": "unauthorized",
  "message": "Invalid email or password"
}

// 403 Forbidden - Account locked
{
  "error": "forbidden",
  "message": "Account temporarily locked. Try again in 30 minutes."
}
```

**Example:**

```bash
curl -X POST http://localhost:5000/login \
  -d "email=demo@spendly.com" \
  -d "password=demo123" \
  -c cookies.txt \
  -L
```

---

#### Logout

Terminate the current user session.

```http
GET /logout
```

**Success Response (302 Found):**

Redirects to `/` with session cookie cleared.

**Example:**

```bash
curl -X GET http://localhost:5000/logout \
  -b cookies.txt \
  -L
```

---

### User Endpoints

#### Get User Profile

Retrieve the authenticated user's profile and dashboard data.

```http
GET /profile
```

**Authentication Required:** Yes

**Query Parameters:**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| start_date | string | No | Filter start date (YYYY-MM-DD) |
| end_date | string | No | Filter end date (YYYY-MM-DD) |

**Success Response (200 OK):**

Renders HTML dashboard with:
- User information (name, email, initials, member since)
- Summary statistics (total spent, transaction count, top category)
- Recent transactions (up to 10)
- Category breakdown with percentages

**Data Structure:**

```json
{
  "user": {
    "name": "John Doe",
    "email": "john@example.com",
    "initials": "JD",
    "member_since": "August 2026"
  },
  "stats": [
    {
      "label": "Total spent",
      "value": "₹12,450.00",
      "sublabel": "this month"
    },
    {
      "label": "Transactions",
      "value": "23",
      "sublabel": "logged"
    },
    {
      "label": "Top category",
      "value": "Food & Dining",
      "sublabel": "₹4,320.00"
    }
  ],
  "transactions": [
    {
      "date": "2026-08-01",
      "description": "Grocery shopping",
      "category": "Food & Dining",
      "amount": "125.50"
    }
  ],
  "categories": [
    {
      "name": "Food & Dining",
      "amount": 4320.00,
      "pct": 35
    },
    {
      "name": "Transportation",
      "amount": 2150.00,
      "pct": 17
    }
  ]
}
```

**Examples:**

```bash
# Get current month dashboard
curl http://localhost:5000/profile \
  -b cookies.txt

# Get dashboard with date filter
curl "http://localhost:5000/profile?start_date=2026-07-01&end_date=2026-07-31" \
  -b cookies.txt
```

**Error Responses:**

```json
// 401 Unauthorized - Not logged in
{
  "error": "unauthorized",
  "message": "Authentication required"
}
```

---

### Expense Endpoints

#### List Expenses (Planned)

Retrieve a paginated list of expenses for the authenticated user.

```http
GET /api/expenses
```

**Authentication Required:** Yes

**Query Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| page | integer | No | 1 | Page number |
| per_page | integer | No | 20 | Items per page (max 100) |
| start_date | string | No | - | Filter by start date (YYYY-MM-DD) |
| end_date | string | No | - | Filter by end date (YYYY-MM-DD) |
| category | string | No | - | Filter by category name |
| min_amount | number | No | - | Minimum amount filter |
| max_amount | number | No | - | Maximum amount filter |
| sort | string | No | date_desc | Sort order: `date_asc`, `date_desc`, `amount_asc`, `amount_desc` |

**Success Response (200 OK):**

```json
{
  "data": [
    {
      "id": 123,
      "user_id": 456,
      "category_id": 2,
      "category": "Food & Dining",
      "amount": 125.50,
      "date": "2026-08-01",
      "description": "Grocery shopping",
      "merchant": "Whole Foods",
      "payment_method": "credit_card",
      "tags": ["groceries", "weekly"],
      "created_at": "2026-08-01T14:30:00Z",
      "updated_at": "2026-08-01T14:30:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "per_page": 20,
    "total": 150,
    "pages": 8,
    "has_next": true,
    "has_prev": false
  },
  "summary": {
    "total_amount": 12450.00,
    "count": 150,
    "average": 83.00
  }
}
```

**Example:**

```bash
curl "http://localhost:5000/api/expenses?start_date=2026-08-01&category=Food+%26+Dining" \
  -H "Authorization: Bearer <token>"
```

---

#### Get Expense (Planned)

Retrieve details for a specific expense.

```http
GET /api/expenses/:id
```

**Authentication Required:** Yes

**URL Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| id | integer | Expense ID |

**Success Response (200 OK):**

```json
{
  "id": 123,
  "user_id": 456,
  "category_id": 2,
  "category": "Food & Dining",
  "amount": 125.50,
  "date": "2026-08-01",
  "description": "Grocery shopping",
  "merchant": "Whole Foods",
  "payment_method": "credit_card",
  "reference_number": "TXN-2026-08-001",
  "tags": ["groceries", "weekly"],
  "receipt": {
    "id": 789,
    "url": "https://s3.amazonaws.com/spendly-receipts/...",
    "filename": "receipt_20260801.pdf"
  },
  "created_at": "2026-08-01T14:30:00Z",
  "updated_at": "2026-08-01T14:30:00Z"
}
```

**Error Responses:**

```json
// 404 Not Found
{
  "error": "not_found",
  "message": "Expense not found"
}

// 403 Forbidden - Not owner
{
  "error": "forbidden",
  "message": "You do not have permission to access this expense"
}
```

**Example:**

```bash
curl http://localhost:5000/api/expenses/123 \
  -H "Authorization: Bearer <token>"
```

---

#### Create Expense (Planned)

Create a new expense entry.

```http
POST /api/expenses
Content-Type: application/json
```

**Authentication Required:** Yes

**Request Body:**

```json
{
  "category": "Food & Dining",
  "amount": 125.50,
  "date": "2026-08-01",
  "description": "Grocery shopping",
  "merchant": "Whole Foods",
  "payment_method": "credit_card",
  "tags": ["groceries", "weekly"]
}
```

**Parameters:**

| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| category | string | Yes | Must be valid category name |
| amount | number | Yes | > 0, max 999,999,999.99 |
| date | string | Yes | YYYY-MM-DD format, not in future |
| description | string | No | Max 500 characters |
| merchant | string | No | Max 255 characters |
| payment_method | string | No | One of: cash, credit_card, debit_card, bank_transfer, digital_wallet, check, other |
| reference_number | string | No | Max 100 characters |
| tags | array[string] | No | Array of tag strings |

**Success Response (201 Created):**

```json
{
  "id": 124,
  "user_id": 456,
  "category_id": 2,
  "category": "Food & Dining",
  "amount": 125.50,
  "date": "2026-08-01",
  "description": "Grocery shopping",
  "merchant": "Whole Foods",
  "payment_method": "credit_card",
  "tags": ["groceries", "weekly"],
  "created_at": "2026-08-01T14:30:00Z",
  "updated_at": "2026-08-01T14:30:00Z"
}
```

**Error Responses:**

```json
// 400 Bad Request - Invalid amount
{
  "error": "validation_error",
  "message": "Amount must be greater than 0"
}

// 400 Bad Request - Future date
{
  "error": "validation_error",
  "message": "Date cannot be in the future"
}

// 422 Unprocessable Entity - Invalid category
{
  "error": "validation_error",
  "message": "Category 'Invalid Category' not found"
}
```

**Example:**

```bash
curl -X POST http://localhost:5000/api/expenses \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "category": "Food & Dining",
    "amount": 125.50,
    "date": "2026-08-01",
    "description": "Grocery shopping",
    "merchant": "Whole Foods",
    "payment_method": "credit_card",
    "tags": ["groceries", "weekly"]
  }'
```

---

#### Update Expense (Planned)

Update an existing expense.

```http
PUT /api/expenses/:id
Content-Type: application/json
```

**Authentication Required:** Yes (must be owner)

**Request Body:** Same as Create Expense (all fields optional)

**Success Response (200 OK):** Returns updated expense

**Error Responses:** Same as Create Expense, plus 403 if not owner

---

#### Delete Expense (Planned)

Soft delete an expense.

```http
DELETE /api/expenses/:id
```

**Authentication Required:** Yes (must be owner)

**Success Response (204 No Content):**

No response body.

**Error Responses:**

```json
// 404 Not Found
{
  "error": "not_found",
  "message": "Expense not found"
}

// 403 Forbidden
{
  "error": "forbidden",
  "message": "You do not have permission to delete this expense"
}
```

**Example:**

```bash
curl -X DELETE http://localhost:5000/api/expenses/123 \
  -H "Authorization: Bearer <token>"
```

---

### Category Endpoints (Planned)

#### List Categories

Get all active expense categories.

```http
GET /api/categories
```

**Success Response (200 OK):**

```json
{
  "data": [
    {
      "id": 1,
      "name": "Food & Dining",
      "icon": "🍽️",
      "color": "#FF6B6B",
      "sort_order": 1
    },
    {
      "id": 2,
      "name": "Transportation",
      "icon": "🚗",
      "color": "#4ECDC4",
      "sort_order": 2
    }
  ]
}
```

---

### Static Pages

#### Home Page

```http
GET /
```

Returns landing page HTML.

#### Terms of Service

```http
GET /terms
```

Returns terms of service HTML.

#### Privacy Policy

```http
GET /privacy
```

Returns privacy policy HTML.

---

## Data Models

### User

```json
{
  "id": 123,
  "name": "John Doe",
  "email": "john@example.com",
  "role": "user",
  "is_active": true,
  "is_verified": true,
  "email_verified_at": "2026-08-01T10:00:00Z",
  "last_login_at": "2026-08-02T08:15:00Z",
  "created_at": "2026-08-01T10:00:00Z",
  "updated_at": "2026-08-02T08:15:00Z"
}
```

### Expense

```json
{
  "id": 456,
  "user_id": 123,
  "category_id": 2,
  "category": "Food & Dining",
  "amount": 125.50,
  "date": "2026-08-01",
  "description": "Grocery shopping",
  "merchant": "Whole Foods",
  "payment_method": "credit_card",
  "reference_number": "TXN-001",
  "tags": ["groceries", "weekly"],
  "created_at": "2026-08-01T14:30:00Z",
  "updated_at": "2026-08-01T14:30:00Z"
}
```

### Category

```json
{
  "id": 2,
  "name": "Food & Dining",
  "icon": "🍽️",
  "color": "#FF6B6B",
  "sort_order": 1,
  "is_active": true
}
```

---

## Pagination & Filtering

### Pagination

All list endpoints support cursor or offset-based pagination:

```
GET /api/expenses?page=2&per_page=20
```

**Response includes:**

```json
{
  "data": [...],
  "pagination": {
    "page": 2,
    "per_page": 20,
    "total": 150,
    "pages": 8,
    "has_next": true,
    "has_prev": true
  }
}
```

### Filtering

Combine multiple filters with `&`:

```
GET /api/expenses?category=Food&min_amount=50&start_date=2026-08-01
```

### Sorting

```
GET /api/expenses?sort=amount_desc
```

Available sort options: `date_asc`, `date_desc`, `amount_asc`, `amount_desc`, `created_asc`, `created_desc`

---

## Versioning

The API uses URL-based versioning:

- **Current:** No version prefix (implies v1)
- **Future:** `/api/v2/expenses`

**Deprecation Policy:**
- Minimum 6 months notice before deprecating an endpoint
- Old versions supported for 12 months after new version release

---

## Interactive Documentation

**Swagger UI:** `http://localhost:5000/api/docs` (Development)

Interactive API documentation with:
- Try-it-out functionality
- Request/response examples
- Authentication token management
- Schema validation

---

## SDK & Client Libraries

**Official SDKs (Planned):**
- Python: `pip install spendly-client`
- JavaScript: `npm install @spendly/client`
- Ruby: `gem install spendly`

**Example Usage (Python):**

```python
from spendly import SpendlyClient

client = SpendlyClient(api_key="your_api_key")

# Create expense
expense = client.expenses.create(
    category="Food & Dining",
    amount=125.50,
    date="2026-08-01",
    description="Grocery shopping"
)

# List expenses
expenses = client.expenses.list(start_date="2026-08-01", limit=20)
```

---

## Support

- **API Status:** https://status.spendly.com
- **Support Email:** api-support@spendly.com
- **Developer Forum:** https://community.spendly.com

---

**Maintained by:** Spendly API Team  
**Review Frequency:** Monthly  
**Next Review:** 2026-09-02
