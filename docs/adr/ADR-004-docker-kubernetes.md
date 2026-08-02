# ADR-004: Docker + Kubernetes Deployment Strategy

**Status:** Accepted  
**Date:** 2026-07-25  
**Authors:** DevOps Team, Engineering Lead  
**Reviewers:** CTO, Infrastructure Team

## Context

Spendly needs a production deployment strategy that provides:

1. **Consistency:** Same environment in dev, staging, and production
2. **Scalability:** Ability to scale horizontally as user base grows
3. **High Availability:** Zero-downtime deployments and automatic recovery
4. **Portability:** Not locked into specific cloud provider
5. **Cost Efficiency:** Efficient resource utilization
6. **Developer Experience:** Easy local development and testing

**Current State:**
- Local development: Python virtual environment
- No production deployment yet
- Manual processes for environment setup

## Decision

We will adopt **Docker for containerization** and **Kubernetes for orchestration** as our deployment platform.

**Components:**
- Docker containers for application packaging
- Kubernetes for orchestration, scaling, and lifecycle management
- Helm charts for deployment templating
- Docker Compose for local development

## Rationale

**Why Docker:**

1. **Consistency:** "Works on my machine" → "Works everywhere"
2. **Isolation:** Application dependencies isolated from host system
3. **Portability:** Same container runs on any Docker-compatible system
4. **Efficiency:** Lightweight compared to VMs (shares kernel)
5. **Ecosystem:** Huge ecosystem of pre-built images (PostgreSQL, Redis, NGINX)
6. **Version Control:** Dockerfile as code, versioned in Git
7. **Fast Startup:** Containers start in seconds
8. **Developer Workflow:** Docker Compose for local multi-container development

**Why Kubernetes:**

1. **Industry Standard:** De facto standard for container orchestration
2. **Auto-Scaling:** Horizontal Pod Autoscaler based on CPU/memory/custom metrics
3. **Self-Healing:** Automatic restart of failed containers
4. **Rolling Updates:** Zero-downtime deployments with automatic rollback
5. **Service Discovery:** Built-in DNS and load balancing
6. **Multi-Cloud:** Runs on AWS (EKS), GCP (GKE), Azure (AKS), on-prem
7. **Declarative Configuration:** Desired state specified in YAML
8. **Ecosystem:** Rich ecosystem (Ingress, Service Mesh, Monitoring)
9. **Future-Proof:** Ready for microservices if/when we need them

**Deployment Architecture:**

```
┌─────────────────────────────────────────────┐
│         Kubernetes Cluster                  │
│                                             │
│  ┌─────────────────────────────────────┐  │
│  │  Ingress Controller (NGINX)          │  │
│  └──────────────┬──────────────────────┘  │
│                 │                          │
│  ┌──────────────┼──────────────────────┐  │
│  │   Service: spendly-app              │  │
│  │   (LoadBalancer)                    │  │
│  └──────────────┬──────────────────────┘  │
│                 │                          │
│  ┌──────────────┴──────────────────────┐  │
│  │   Deployment: spendly-app           │  │
│  │   Replicas: 3                       │  │
│  │                                     │  │
│  │   ┌────────┐ ┌────────┐ ┌────────┐│  │
│  │   │ Pod 1  │ │ Pod 2  │ │ Pod 3  ││  │
│  │   │ Flask  │ │ Flask  │ │ Flask  ││  │
│  │   └────────┘ └────────┘ └────────┘│  │
│  └─────────────────────────────────────┘  │
│                                             │
│  ┌─────────────────────────────────────┐  │
│  │   StatefulSet: PostgreSQL            │  │
│  │   Persistent Volume                  │  │
│  └─────────────────────────────────────┘  │
│                                             │
│  ┌─────────────────────────────────────┐  │
│  │   StatefulSet: Redis                 │  │
│  │   Persistent Volume                  │  │
│  └─────────────────────────────────────┘  │
└─────────────────────────────────────────────┘
```

## Alternatives Considered

### Option 1: Virtual Machines (EC2/Compute Engine)

**Pros:**
- Simple to understand
- Full control over environment
- Familiar to team

**Cons:**
- Slow to provision (minutes vs. seconds)
- Resource intensive (each VM runs full OS)
- Manual scaling and updates
- Environment drift (configuration differences between servers)
- No built-in service discovery or load balancing

**Why Rejected:** VMs are too heavyweight and manual. Container orchestration provides automation we need for growth.

### Option 2: Platform-as-a-Service (Heroku, Google App Engine)

**Pros:**
- Zero infrastructure management
- Automatic scaling
- Built-in CI/CD
- Fast to deploy

**Cons:**
- Vendor lock-in (difficult to migrate)
- Limited customization (buildpack constraints)
- Expensive at scale ($$$)
- Less control over infrastructure
- Limited debugging capabilities

**Why Rejected:** Cost prohibitive for SaaS business model. Vendor lock-in unacceptable for enterprise product. Need more control for compliance (SOC 2).

### Option 3: Docker Swarm

**Pros:**
- Simpler than Kubernetes
- Built into Docker
- Easier learning curve
- Good for small deployments

**Cons:**
- Smaller ecosystem than Kubernetes
- Less mature tooling
- Fewer features (no StatefulSets, no advanced scheduling)
- Less industry adoption (Kubernetes won mindshare)
- Limited career growth opportunity for engineers

**Why Rejected:** Kubernetes is the industry standard. Investing in Swarm limits future hiring pool and doesn't prepare us for scale.

### Option 4: Serverless Containers (AWS Fargate, Google Cloud Run)

**Pros:**
- No cluster management
- Pay only for container runtime
- Automatic scaling

**Cons:**
- Vendor lock-in (AWS/GCP specific)
- Limited to specific runtimes
- Cold start latency
- More expensive per request than Kubernetes
- Less control over networking and storage

**Why Rejected:** Vendor lock-in unacceptable. Cost model doesn't work for always-on web application. Kubernetes provides more flexibility.

### Option 5: Nomad + Consul + Vault (HashiCorp Stack)

**Pros:**
- Simpler than Kubernetes
- Unified workflow (Terraform + Nomad + Consul)
- Handles non-containerized workloads
- Good for hybrid cloud

**Cons:**
- Smaller ecosystem than Kubernetes
- Fewer managed offerings (mostly self-hosted)
- Team lacks HashiCorp expertise
- Smaller talent pool for hiring

**Why Rejected:** Kubernetes has larger ecosystem and talent pool. Managed Kubernetes offerings (EKS, GKE) reduce operational burden.

## Consequences

### Positive Consequences

1. **Scalability:** Horizontal scaling via HPA (3 → 20 pods automatically)
2. **High Availability:** Multi-zone deployment, automatic failover
3. **Zero-Downtime Deployments:** Rolling updates with health checks
4. **Self-Healing:** Crashed containers automatically restarted
5. **Resource Efficiency:** Pack multiple containers per node, better utilization
6. **Developer Productivity:** Local development mirrors production (Docker Compose)
7. **Portability:** Can run on any cloud or on-premises
8. **Observability:** Built-in metrics, logs aggregation, distributed tracing ready
9. **Security:** Network policies, secrets management, RBAC

### Negative Consequences

1. **Learning Curve:** Team must learn Docker and Kubernetes concepts
2. **Operational Complexity:** More moving parts than VM deployment
3. **Debugging Challenges:** Container logs, exec into pods, network policies
4. **Initial Setup Time:** 2-3 weeks to set up cluster, CI/CD, monitoring
5. **Cost:** Managed Kubernetes control plane costs (~$70-150/month)
6. **Over-Engineering Risk:** May be overkill for current scale (3 pods sufficient)

### Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Learning curve delays launch | Medium | Training, pair programming, managed Kubernetes (EKS) reduces ops burden |
| Container security vulnerabilities | High | Image scanning (Trivy), regular base image updates, read-only filesystems |
| Kubernetes cluster failure | Critical | Multi-zone deployment, managed control plane (AWS EKS), disaster recovery plan |
| Resource exhaustion (memory leak) | Medium | Resource limits on containers, monitoring alerts, automatic restart |
| Configuration drift between environments | Medium | Infrastructure as Code (Terraform), Helm charts for consistency |
| Cost overruns | Low | Set resource quotas, use autoscaling policies, monitor costs |

## Implementation

**Phase 1: Local Development (Week 1)**
- [x] Create Dockerfile for Flask application
- [x] Create docker-compose.yml (app + PostgreSQL + Redis)
- [x] Document local Docker setup in DEVELOPER_GUIDE.md
- [x] Test full application stack in Docker

**Phase 2: Kubernetes Manifests (Week 2)**
- [x] Create Kubernetes Deployment for application
- [x] Create Kubernetes Service (LoadBalancer)
- [x] Create Kubernetes ConfigMap (environment variables)
- [x] Create Kubernetes Secret (database credentials)
- [x] Create StatefulSet for PostgreSQL (if not using managed DB)
- [x] Create StatefulSet for Redis

**Phase 3: Helm Charts (Week 3)**
- [x] Create Helm chart for application
- [x] Parameterize values (replicas, image tag, resources)
- [x] Create values files for dev/staging/prod
- [x] Test Helm install/upgrade/rollback

**Phase 4: CI/CD Pipeline (Week 4)**
- [ ] Set up GitHub Actions for Docker image build
- [ ] Push images to container registry (Docker Hub / ECR)
- [ ] Automate Helm deployment on merge to main
- [ ] Add smoke tests post-deployment

**Phase 5: Production Cluster (Week 5)**
- [ ] Provision managed Kubernetes cluster (AWS EKS)
- [ ] Configure cluster autoscaling
- [ ] Set up Ingress controller (NGINX)
- [ ] Configure TLS certificates (Let's Encrypt / ACM)
- [ ] Deploy monitoring stack (Prometheus + Grafana)
- [ ] Deploy logging stack (ELK / CloudWatch)

**Phase 6: Production Deployment (Week 6)**
- [ ] Deploy application to production
- [ ] Configure autoscaling (HPA: 3-20 pods)
- [ ] Set up health checks and readiness probes
- [ ] Test rolling update (deploy new version)
- [ ] Test rollback procedure
- [ ] Document runbook procedures

**Timeline:** 6 weeks  
**Owner:** DevOps Team  
**Status:** Phase 3 complete, Phase 4 in progress

## Configuration

**Dockerfile:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "app:app"]
```

**Kubernetes Deployment:**
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: spendly-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: spendly-app
  template:
    metadata:
      labels:
        app: spendly-app
    spec:
      containers:
      - name: spendly-app
        image: spendly/app:1.0.0
        ports:
        - containerPort: 5000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: spendly-secrets
              key: database-url
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health/live
            port: 5000
          initialDelaySeconds: 10
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 5000
          initialDelaySeconds: 5
          periodSeconds: 5
```

**HorizontalPodAutoscaler:**
```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: spendly-app-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: spendly-app
  minReplicas: 3
  maxReplicas: 20
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

## Validation

**Success Metrics:**

| Metric | Target | Status |
|--------|--------|--------|
| **Deployment Time** | < 5 minutes | 🔄 Pending |
| **Uptime** | 99.9% | 🔄 Pending |
| **Auto-Scale Time** | < 2 minutes | 🔄 Pending |
| **Rollback Time** | < 3 minutes | 🔄 Pending |
| **Pod Startup Time** | < 30 seconds | ✅ Achieved |

**Review Date:** 2026-10-25 (90 days post-production deployment)

## References

- Kubernetes Documentation: https://kubernetes.io/docs/
- Docker Documentation: https://docs.docker.com/
- Helm Documentation: https://helm.sh/docs/
- Implementation: `/k8s/`, `/helm/`, `/Dockerfile`, `/docker-compose.yml`
- Deployment Guide: `/docs/DEPLOYMENT.md`
- Operations Runbook: `/docs/OPERATIONS.md`

## Revision History

| Date | Change | Author |
|------|--------|--------|
| 2026-07-25 | Initial draft | DevOps Team |
| 2026-07-30 | Reviewed and accepted | CTO, Infrastructure Team |
| 2026-08-02 | Updated implementation status | DevOps Team |
