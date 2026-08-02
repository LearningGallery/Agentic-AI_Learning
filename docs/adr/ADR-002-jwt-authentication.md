# ADR-002: JWT vs Session-Based Authentication

**Status:** Accepted  
**Date:** 2026-07-18  
**Authors:** Engineering Team  
**Reviewers:** Security Team, Technical Lead

## Context

Spendly needs to support two types of clients:

1. **Web Browser Users:** Accessing the application via HTML/CSS/JavaScript UI
2. **API Consumers:** Mobile apps (future), third-party integrations, CLI tools

Our authentication system must:
- Support both browser sessions and programmatic API access
- Be stateless for horizontal scaling (no sticky sessions)
- Provide secure token management
- Enable token revocation when needed
- Follow security best practices (OWASP)

**Current State:**
- Flask session-based authentication using signed cookies
- Sessions stored server-side in Redis
- Works well for browser clients but not suitable for API clients

## Decision

We will implement a **hybrid authentication approach**:

1. **Session-based authentication** for web browser clients (existing)
2. **JWT (JSON Web Token) authentication** for API clients (new)

Both authentication methods will coexist, allowing us to serve different client types optimally.

## Rationale

**Why Hybrid Approach:**

1. **Best of Both Worlds:**
   - Sessions for browsers: Automatic cookie handling, better UX
   - JWT for APIs: Stateless, portable, standard format

2. **Client-Appropriate Security:**
   - Browsers get HTTPOnly cookies (immune to XSS)
   - APIs get Bearer tokens (standard Authorization header)

3. **Gradual Migration:**
   - Existing web UI continues working unchanged
   - New API endpoints adopt JWT without breaking changes

4. **Flexibility:**
   - Mobile apps use JWT (no cookie support needed)
   - Web UI can migrate to JWT in future if desired
   - Third-party integrations use JWT (standard OAuth2 flow)

**Why JWT for APIs:**

1. **Stateless:** No server-side session storage required for JWT validation
2. **Scalable:** Any application instance can validate tokens independently
3. **Cross-Domain:** Works across different domains/subdomains
4. **Standard:** Industry-standard format (RFC 7519), widely supported
5. **Self-Contained:** Contains user identity and permissions (no DB lookup per request)
6. **Microservices-Ready:** Can be validated by multiple services

**Why Keep Sessions for Web:**

1. **Security:** HTTPOnly cookies cannot be accessed by JavaScript (XSS protection)
2. **User Experience:** Automatic cookie handling by browser
3. **Revocation:** Server-side sessions can be immediately invalidated
4. **CSRF Protection:** Flask-WTF CSRF tokens work naturally with sessions
5. **No Migration Needed:** Existing web UI continues working

## Alternatives Considered

### Option 1: Sessions Only (Status Quo)
**Pros:**
- Simple, already implemented
- Good security for web browsers
- Immediate revocation support

**Cons:**
- Requires sticky sessions or shared Redis for load balancing
- Not suitable for mobile apps or third-party APIs
- Cookies don't work well across different domains
- API clients must manage cookies (non-standard)

**Why Rejected:** Does not support non-browser API clients well. Forces API consumers to manage cookies instead of standard Authorization headers.

### Option 2: JWT Only (Replace Sessions)
**Pros:**
- Stateless, highly scalable
- Single authentication mechanism
- Works for all client types

**Cons:**
- Cannot revoke JWTs without token blacklist (adds state)
- Storing JWT in localStorage vulnerable to XSS
- Larger than session IDs (3x-4x size)
- Requires major refactoring of existing web UI
- CSRF protection requires additional implementation

**Why Rejected:** Introduces XSS risk for web clients and requires significant refactoring of working code. Revoking JWTs requires maintaining a blacklist, which reintroduces state.

### Option 3: OAuth2 Only
**Pros:**
- Industry standard for third-party authorization
- Rich ecosystem of libraries and tools
- Supports various grant types

**Cons:**
- Overkill for first-party clients (web UI, official mobile app)
- Complex to implement and maintain
- Requires authorization server infrastructure
- Adds latency (token exchange flow)

**Why Rejected:** OAuth2 is designed for third-party authorization ("sign in with Google"). Our primary need is first-party authentication. We can add OAuth2 later for third-party integrations.

### Option 4: API Keys
**Pros:**
- Very simple to implement
- Long-lived, easy to manage
- Standard for public APIs

**Cons:**
- No expiration (security risk)
- Cannot encode user context (permissions, roles)
- Difficult to implement fine-grained access control
- Not suitable for user-to-server authentication (only server-to-server)

**Why Rejected:** API keys are for machine-to-machine authentication. We need user-to-server authentication with short-lived tokens.

## Consequences

### Positive Consequences

1. **Mobile App Support:** Native mobile apps can authenticate with JWT
2. **Third-Party Integrations:** Standard Bearer token authentication
3. **Horizontal Scaling:** JWT validation doesn't require shared state
4. **Flexibility:** Can choose best auth method per client type
5. **Future-Proof:** Enables microservices architecture (JWT can be validated by any service)
6. **Developer Experience:** Standard OAuth2-like flow familiar to developers

### Negative Consequences

1. **Increased Complexity:** Two authentication systems to maintain
2. **Token Management:** Need to implement refresh token rotation
3. **Storage Overhead:** JWT tokens larger than session IDs
4. **Revocation Complexity:** Must implement token blacklist for immediate revocation
5. **Testing Overhead:** Must test both authentication methods

### Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| JWT secret leak | Critical | Store in environment variable, rotate regularly, use strong random secret (32+ bytes) |
| Token theft | High | Short expiration (15 min), HTTPS only, refresh token rotation |
| Timing attacks on token validation | Medium | Use constant-time comparison for signatures |
| Token blacklist grows unbounded | Medium | Auto-expire blacklist entries after token expiration time |
| Confusion between auth methods | Low | Clear API documentation, separate endpoints (/login vs /api/auth/login) |

## Implementation

**Phase 1: JWT Infrastructure (Week 1)**
- [x] Install Flask-JWT-Extended
- [x] Configure JWT secret key (environment variable)
- [x] Set token expiration (access: 15 min, refresh: 30 days)
- [x] Create JWT token generation functions
- [x] Implement token validation middleware

**Phase 2: API Endpoints (Week 2)**
- [ ] Create `/api/auth/login` endpoint (returns JWT)
- [ ] Create `/api/auth/refresh` endpoint (refresh token rotation)
- [ ] Create `/api/auth/logout` endpoint (blacklist token)
- [ ] Add `@jwt_required()` decorator to protected API routes
- [ ] Update API documentation with JWT examples

**Phase 3: Token Blacklist (Week 3)**
- [ ] Implement Redis-based token blacklist
- [ ] Add blacklist check to token validation
- [ ] Create admin endpoint to revoke user tokens
- [ ] Implement automatic blacklist cleanup

**Phase 4: Testing & Documentation (Week 4)**
- [ ] Write integration tests for JWT flow
- [ ] Test token refresh rotation
- [ ] Test token revocation
- [ ] Document JWT usage in API.md
- [ ] Create example API client in Python

**Timeline:** 4 weeks  
**Owner:** Backend Team  
**Status:** Phase 1 complete, Phase 2 in progress

## Token Structure

**Access Token (15-minute expiration):**
```json
{
  "sub": "user_123",
  "email": "user@example.com",
  "role": "user",
  "iat": 1659449600,
  "exp": 1659450500,
  "jti": "unique_token_id",
  "type": "access"
}
```

**Refresh Token (30-day expiration):**
```json
{
  "sub": "user_123",
  "iat": 1659449600,
  "exp": 1662041600,
  "jti": "unique_token_id",
  "type": "refresh"
}
```

## Authentication Flow

**Web Browser (Session-based):**
```
1. User submits login form → POST /login
2. Server validates credentials
3. Server creates session in Redis
4. Server sets session cookie (HTTPOnly, Secure, SameSite)
5. Browser includes cookie in subsequent requests
```

**API Client (JWT-based):**
```
1. Client submits credentials → POST /api/auth/login
2. Server validates credentials
3. Server generates access token (15 min) and refresh token (30 days)
4. Client stores tokens securely
5. Client includes access token in Authorization header: Bearer <token>
6. When access token expires, use refresh token → POST /api/auth/refresh
7. Server returns new access token and rotates refresh token
```

## Validation

**Success Metrics:**

| Metric | Target | Status |
|--------|--------|--------|
| **JWT Validation Latency** | < 5ms | 🔄 Pending |
| **Token Blacklist Hit Rate** | < 1% | 🔄 Pending |
| **Refresh Token Success Rate** | > 99% | 🔄 Pending |
| **Zero Security Incidents** | 100% | 🔄 Pending |

**Review Date:** 2026-10-18 (90 days post-implementation)

## References

- JWT Specification (RFC 7519): https://tools.ietf.org/html/rfc7519
- Flask-JWT-Extended: https://flask-jwt-extended.readthedocs.io/
- OWASP JWT Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html
- Implementation: `/auth.py`, `/api/auth.py`
- API Documentation: `/docs/API.md`

## Revision History

| Date | Change | Author |
|------|--------|--------|
| 2026-07-18 | Initial draft | Engineering Team |
| 2026-07-22 | Reviewed and accepted | Security Team, Technical Lead |
| 2026-08-02 | Updated implementation status | Engineering Team |
