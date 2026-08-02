# ADR-003: Monolithic vs Microservices Architecture

**Status:** Accepted  
**Date:** 2026-07-20  
**Authors:** Architecture Team  
**Reviewers:** CTO, Engineering Lead

## Context

As Spendly transitions to an enterprise-grade application, we need to decide on the optimal architectural style. The application currently exists as a monolithic Flask application serving both web pages and API endpoints.

**Key Considerations:**
- Current team size: 3 engineers
- Expected user base: 10,000 users within 6 months
- Transaction volume: ~500,000 expenses/month projected
- Development velocity: Need rapid feature iteration
- Deployment complexity: Limited DevOps resources
- Technical debt: Manageable, well-organized codebase

## Decision

We will continue with a **modular monolithic architecture** for the foreseeable future (12-18 months), with clear internal boundaries that enable future extraction to microservices if needed.

**Characteristics:**
- Single deployable unit (Flask application)
- Clear module boundaries (models, queries, routes)
- Shared database with logical separation
- Ability to scale horizontally (stateless application tier)
- Internal APIs that could become external REST APIs later

## Rationale

**Why Monolith (For Now):**

1. **Team Velocity:** Small team benefits from code colocation and shared context
2. **Operational Simplicity:** Single deployment, monitoring, and debugging surface
3. **ACID Transactions:** Cross-domain operations (user + expense creation) remain atomic
4. **Refactoring Ease:** Changing interfaces doesn't require versioning/coordination
5. **Cost Efficiency:** Single application instance cheaper than multiple services
6. **Faster Development:** No distributed systems complexity (no service discovery, inter-service auth, etc.)
7. **Sufficient Scale:** Monoliths scale to millions of users (GitHub, Shopify started as monoliths)

**Why NOT Microservices (Yet):**

1. **Premature Optimization:** Current scale doesn't justify microservices complexity
2. **Team Size:** 3 engineers cannot effectively manage 5+ services
3. **Network Overhead:** Inter-service calls add latency
4. **Data Consistency:** Distributed transactions complex and error-prone
5. **Deployment Complexity:** Requires orchestration, service mesh, etc.
6. **Debugging Difficulty:** Tracing requests across services harder than single app
7. **DevOps Burden:** Each service needs CI/CD, monitoring, alerting

**Modular Design (Preparation for Future):**

We will structure the monolith with clear boundaries:

```
expense-tracker/
├── models/           # Domain models (User, Expense, Budget)
├── queries/          # Business logic layer
├── api/              # API endpoints (RESTful, could become separate service)
├── web/              # Web UI routes (could become separate service)
├── services/         # Shared services (email, notifications)
└── integrations/     # Third-party integrations (could become separate service)
```

These modules communicate via well-defined interfaces, making future extraction straightforward.

## Alternatives Considered

### Option 1: Immediate Microservices

**Architecture:**
- User Service (authentication, profile)
- Expense Service (CRUD operations)
- Analytics Service (reporting, aggregations)
- Notification Service (email, push)
- API Gateway (routing, rate limiting)

**Pros:**
- Independent scaling of services
- Team ownership (dedicated service per engineer)
- Technology flexibility (different languages/frameworks per service)
- Fault isolation (one service failure doesn't take down entire system)

**Cons:**
- 5x operational overhead (5 services to deploy, monitor, debug)
- Distributed transactions complexity (Saga pattern, eventual consistency)
- Network latency between services
- Testing complexity (integration tests require all services running)
- 3-person team spread too thin across 5 services
- Premature at current scale (10K users don't require this complexity)

**Why Rejected:** The complexity costs outweigh the benefits at our current scale and team size. The rule of thumb is: "Don't build microservices until the monolith is too slow or the team is too large."

### Option 2: Serverless (AWS Lambda)

**Architecture:**
- Functions for each API endpoint
- DynamoDB or Aurora Serverless for data
- API Gateway for routing
- EventBridge for async processing

**Pros:**
- No server management
- Automatic scaling
- Pay-per-request pricing
- Built-in high availability

**Cons:**
- Cold start latency (500ms-2s)
- Limited request duration (15 min max)
- Complex local development
- Vendor lock-in (AWS-specific)
- Difficult to debug distributed traces
- State management challenges (connections, sessions)
- Cost unpredictable at scale

**Why Rejected:** Cold starts harm user experience for web application. Strong coupling to AWS makes migration difficult. Team lacks serverless expertise.

### Option 3: Modular Monolith with Vertical Slicing

**Architecture:**
- Feature-based modules instead of layer-based
- Each feature (e.g., "expense tracking") contains its own routes, queries, models
- Shared kernel for common utilities

**Pros:**
- High cohesion within features
- Easy to understand complete feature in one place
- Aligns with domain-driven design

**Cons:**
- Risk of code duplication across features
- Shared models become coupling point
- Harder to extract single feature to service (entangled dependencies)

**Why Rejected:** Our current layer-based structure (routes → queries → models) works well and is familiar to team. Vertical slicing offers marginal benefit at this stage.

## Consequences

### Positive Consequences

1. **Rapid Development:** Team can iterate quickly without inter-service coordination
2. **Simple Deployment:** Single Docker image, single Kubernetes deployment
3. **Easier Debugging:** All code in one process, stack traces complete
4. **Atomic Transactions:** Database transactions work naturally across domains
5. **Lower Infrastructure Cost:** Single application instance + database
6. **Faster Onboarding:** New engineers understand entire system quickly
7. **Refactoring Freedom:** Can reorganize code without versioning APIs

### Negative Consequences

1. **Scaling Granularity:** Must scale entire application, not individual components
2. **Deployment Risk:** Bug in one module can affect entire application
3. **Technology Lock-In:** All code must be Python/Flask (can't use different languages)
4. **Team Conflicts:** Multiple engineers working in same codebase (merge conflicts)
5. **Long Build Times:** As codebase grows, build/test time increases

### Risks and Mitigations

| Risk | Mitigation |
|------|------------|
| Monolith becomes "big ball of mud" | Enforce module boundaries with code reviews, use import linters to prevent circular dependencies |
| Performance bottleneck in one module slows entire app | Profile application regularly, optimize hot paths, consider read replicas for read-heavy operations |
| Deployment of one feature risks entire system | Implement feature flags, comprehensive testing, canary deployments |
| Database becomes bottleneck | Add read replicas, optimize queries, implement caching layer (Redis) |
| Future microservices extraction difficult | Design with clear module boundaries now, use internal APIs, document coupling points |

## Migration Path to Microservices (If Needed)

**Triggers to Consider Microservices:**
- Application instances > 20 (horizontal scaling inefficient)
- Team size > 10 engineers (coordination overhead high)
- Response time degradation due to resource contention
- Need for polyglot persistence (different databases per domain)
- Regulatory requirements for data isolation

**Extraction Strategy:**

**Phase 1: Extract Read-Heavy Services**
- Analytics/Reporting Service (no writes, can cache aggressively)
- Notification Service (async, already decoupled)

**Phase 2: Extract Independent Domains**
- Authentication Service (once 2FA, OAuth added)
- File Upload Service (receipts, profile pictures)

**Phase 3: Extract Core Domains (Last Resort)**
- Expense Service
- Budget Service
- User Service

**Each extraction requires:**
1. Define service API contract (OpenAPI spec)
2. Extract code to separate repository
3. Create separate database schema
4. Implement inter-service communication (REST or gRPC)
5. Add service discovery and load balancing
6. Update monitoring and alerting
7. Gradual rollout with feature flags

## Implementation

**Immediate Actions:**

- [x] Organize code into clear modules (models/, queries/, api/, web/)
- [x] Document module responsibilities in ARCHITECTURE.md
- [x] Add linting rules to prevent circular dependencies
- [x] Create internal API boundaries (queries layer = future service API)
- [ ] Implement feature flags for safe deployments
- [ ] Add module-level integration tests

**Future Considerations (12-18 months):**

- Monitor scaling metrics (response time, resource usage)
- Track team size and productivity
- Evaluate first service extraction candidate
- Consider API Gateway for future service routing

## Validation

**Success Criteria:**

| Metric | Target | Status |
|--------|--------|--------|
| **Development Velocity** | Ship 2+ features per sprint | ✅ Achieved |
| **Deployment Frequency** | Daily deployments | ✅ Achieved |
| **Response Time (p95)** | < 500ms | ✅ Achieved |
| **Uptime** | 99.9% | 🔄 Measuring |
| **Team Satisfaction** | No complaints about architecture | ✅ Positive |

**Review Date:** 2027-02-01 (6 months post-acceptance)

**Decision Criteria for Microservices Migration:**
- If any metric above significantly degrades, reevaluate
- If team size grows to 10+ engineers, reconsider
- If independent scaling of modules becomes critical

## References

- Martin Fowler - Monolith First: https://martinfowler.com/bliki/MonolithFirst.html
- Sam Newman - Building Microservices (Book)
- Shopify's Modular Monolith: https://shopify.engineering/deconstructing-monolith-designing-software-maximizes-developer-productivity
- Implementation: Current `/expense-tracker` structure
- Related: ADR-001 (PostgreSQL enables future sharding)

## Revision History

| Date | Change | Author |
|------|--------|--------|
| 2026-07-20 | Initial draft | Architecture Team |
| 2026-07-25 | Reviewed and accepted | CTO, Engineering Lead |
| 2026-08-02 | Added validation metrics | Engineering Team |
