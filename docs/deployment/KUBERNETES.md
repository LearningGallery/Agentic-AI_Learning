# Kubernetes Deployment Guide for Spendly

This guide covers deploying the Spendly application to a Kubernetes cluster using either raw manifests or Helm charts.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Architecture Overview](#architecture-overview)
- [Deployment Methods](#deployment-methods)
- [Using Kubernetes Manifests](#using-kubernetes-manifests)
- [Using Helm Charts](#using-helm-charts)
- [Configuration](#configuration)
- [Monitoring and Operations](#monitoring-and-operations)
- [Troubleshooting](#troubleshooting)
- [Scaling](#scaling)
- [Security](#security)

## Prerequisites

### Required Tools

- `kubectl` 1.25 or higher
- `helm` 3.0 or higher (for Helm deployment)
- Access to a Kubernetes cluster (1.25+)
- Container registry access (Docker Hub, GCR, ECR, etc.)

### Cluster Requirements

- **Minimum:** 3 nodes, 8GB RAM per node, 4 vCPUs per node
- **Storage:** Dynamic volume provisioning with a StorageClass
- **Networking:** CNI plugin supporting Network Policies (Calico, Cilium, Weave)
- **Ingress:** NGINX Ingress Controller or similar
- **Add-ons:**
  - metrics-server (for autoscaling)
  - cert-manager (for TLS certificates)

### Verify Prerequisites

```bash
# Check kubectl connection
kubectl cluster-info
kubectl version

# Check Helm installation
helm version

# Check cluster nodes
kubectl get nodes

# Check storage classes
kubectl get storageclass

# Check ingress controller
kubectl get pods -n ingress-nginx

# Check metrics server
kubectl get deployment metrics-server -n kube-system

# Check cert-manager
kubectl get pods -n cert-manager
```

### Install Missing Components

```bash
# Install metrics-server
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

# Install NGINX Ingress Controller
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install ingress-nginx ingress-nginx/ingress-nginx -n ingress-nginx --create-namespace

# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
```

## Architecture Overview

The Spendly Kubernetes deployment consists of:

1. **Application Tier**
   - Deployment: 2+ replicas of Flask app
   - Service: ClusterIP for internal communication
   - HPA: Auto-scales based on CPU/memory

2. **Database Tier**
   - StatefulSet: PostgreSQL 15
   - PVC: Persistent storage for data
   - Service: Headless service for stable network identity

3. **Cache Tier**
   - Deployment: Redis 7
   - PVC: Persistent storage for cache
   - Service: ClusterIP for internal access

4. **Ingress**
   - Ingress: NGINX with TLS termination
   - Certificate: Let's Encrypt via cert-manager

5. **Security**
   - NetworkPolicies: Restrict pod-to-pod communication
   - Secrets: Encrypted credential storage
   - RBAC: Service account permissions

## Deployment Methods

### Method 1: Kubernetes Manifests (Recommended for learning)

Pros:
- Full control over resources
- Easy to understand and debug
- No additional tooling required

Cons:
- More manual work
- Harder to manage multiple environments

### Method 2: Helm Charts (Recommended for production)

Pros:
- Templating and reusability
- Easy environment management
- Version control and rollbacks
- Package management

Cons:
- Learning curve for Helm
- Additional complexity

## Using Kubernetes Manifests

### Step 1: Prepare Secrets

```bash
# Create secrets file from template
cp k8s/secrets.yaml k8s/secrets.local.yaml

# Generate secure values
SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
POSTGRES_PASSWORD=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
REDIS_PASSWORD=$(python -c "import secrets; print(secrets.token_urlsafe(32))")

# Base64 encode (macOS/Linux)
echo -n "$SECRET_KEY" | base64
echo -n "$JWT_SECRET_KEY" | base64
echo -n "$POSTGRES_PASSWORD" | base64
echo -n "$REDIS_PASSWORD" | base64

# Edit secrets.local.yaml and replace placeholders
vim k8s/secrets.local.yaml
```

### Step 2: Build and Push Docker Image

```bash
# Build the image
docker build -t your-registry/spendly:1.0.0 .

# Tag as latest
docker tag your-registry/spendly:1.0.0 your-registry/spendly:latest

# Push to registry
docker push your-registry/spendly:1.0.0
docker push your-registry/spendly:latest

# Update image reference in k8s/app-deployment.yaml
# Change: image: spendly/app:latest
# To: image: your-registry/spendly:1.0.0
```

### Step 3: Create Namespace

```bash
kubectl apply -f k8s/namespace.yaml
```

### Step 4: Apply Configuration

```bash
# Apply ConfigMap
kubectl apply -f k8s/configmap.yaml

# Apply Secrets
kubectl apply -f k8s/secrets.local.yaml

# Verify
kubectl get configmap -n spendly
kubectl get secrets -n spendly
```

### Step 5: Deploy Storage

```bash
# Create PVCs
kubectl apply -f k8s/pvc.yaml

# Wait for PVCs to be bound
kubectl get pvc -n spendly -w
```

### Step 6: Deploy Database and Cache

```bash
# Deploy PostgreSQL
kubectl apply -f k8s/postgres-statefulset.yaml

# Deploy Redis
kubectl apply -f k8s/redis-deployment.yaml

# Wait for pods to be ready
kubectl get pods -n spendly -w

# Verify health
kubectl exec -it -n spendly spendly-postgres-0 -- pg_isready
kubectl exec -it -n spendly $(kubectl get pod -n spendly -l app.kubernetes.io/component=cache -o jsonpath='{.items[0].metadata.name}') -- redis-cli ping
```

### Step 7: Deploy Services

```bash
kubectl apply -f k8s/services.yaml

# Verify services
kubectl get svc -n spendly
```

### Step 8: Deploy Application

```bash
# Deploy application
kubectl apply -f k8s/app-deployment.yaml

# Wait for rollout
kubectl rollout status deployment/spendly-app -n spendly

# Check pods
kubectl get pods -n spendly -l app.kubernetes.io/component=application
```

### Step 9: Configure Ingress

```bash
# Update ingress with your domain
vim k8s/ingress.yaml
# Change: host: spendly.example.com
# To: host: your-domain.com

# Apply ingress
kubectl apply -f k8s/ingress.yaml

# Check ingress
kubectl get ingress -n spendly
kubectl describe ingress spendly-ingress -n spendly
```

### Step 10: Enable Autoscaling

```bash
# Apply HPA
kubectl apply -f k8s/hpa.yaml

# Check HPA status
kubectl get hpa -n spendly
```

### Step 11: Apply Network Policies

```bash
# Apply network policies
kubectl apply -f k8s/network-policy.yaml

# Verify
kubectl get networkpolicies -n spendly
```

### Step 12: Verify Deployment

```bash
# Check all resources
kubectl get all -n spendly

# Test application
curl https://your-domain.com/health

# View logs
kubectl logs -n spendly -l app.kubernetes.io/component=application --tail=100 -f
```

## Using Helm Charts

### Step 1: Prepare Values File

```bash
# Copy default values
cp helm/spendly/values.yaml helm/spendly/values-prod.yaml

# Edit for your environment
vim helm/spendly/values-prod.yaml
```

Key values to customize:

```yaml
app:
  image:
    repository: your-registry/spendly
    tag: "1.0.0"

ingress:
  hosts:
    - host: your-domain.com
      paths:
        - path: /
          pathType: Prefix

secrets:
  secretKey: "<your-secret-key>"
  jwtSecretKey: "<your-jwt-secret>"
  postgresPassword: "<your-postgres-password>"
  redisPassword: "<your-redis-password>"
```

### Step 2: Install with Helm

```bash
# Create namespace
kubectl create namespace spendly

# Install chart
helm install spendly helm/spendly \
  -n spendly \
  -f helm/spendly/values-prod.yaml

# Or upgrade if already installed
helm upgrade --install spendly helm/spendly \
  -n spendly \
  -f helm/spendly/values-prod.yaml
```

### Step 3: Verify Installation

```bash
# Check release status
helm status spendly -n spendly

# List all resources
helm get all spendly -n spendly

# Check pods
kubectl get pods -n spendly
```

### Helm Operations

```bash
# List releases
helm list -n spendly

# Upgrade release
helm upgrade spendly helm/spendly -n spendly -f helm/spendly/values-prod.yaml

# Rollback release
helm rollback spendly 1 -n spendly

# Uninstall release
helm uninstall spendly -n spendly

# View history
helm history spendly -n spendly
```

## Configuration

### Environment-Specific Configuration

Create separate values files for each environment:

```bash
helm/spendly/
├── values.yaml              # Default values
├── values-dev.yaml          # Development overrides
├── values-staging.yaml      # Staging overrides
└── values-prod.yaml         # Production overrides
```

Deploy to different environments:

```bash
# Development
helm upgrade --install spendly helm/spendly -n spendly-dev -f helm/spendly/values-dev.yaml

# Staging
helm upgrade --install spendly helm/spendly -n spendly-staging -f helm/spendly/values-staging.yaml

# Production
helm upgrade --install spendly helm/spendly -n spendly-prod -f helm/spendly/values-prod.yaml
```

### Secrets Management

#### Using Kubernetes Secrets

```bash
# Create secret from literal values
kubectl create secret generic spendly-app-secrets \
  -n spendly \
  --from-literal=secret-key=your-secret \
  --from-literal=jwt-secret-key=your-jwt-secret

# Create secret from file
kubectl create secret generic spendly-db-secrets \
  -n spendly \
  --from-file=postgres-password=./postgres-password.txt
```

#### Using External Secrets Operator (Recommended)

```bash
# Install External Secrets Operator
helm repo add external-secrets https://charts.external-secrets.io
helm install external-secrets external-secrets/external-secrets -n external-secrets-system --create-namespace

# Create SecretStore (example with AWS Secrets Manager)
kubectl apply -f - <<EOF
apiVersion: external-secrets.io/v1beta1
kind: SecretStore
metadata:
  name: aws-secrets-manager
  namespace: spendly
spec:
  provider:
    aws:
      service: SecretsManager
      region: us-east-1
EOF

# Create ExternalSecret
kubectl apply -f - <<EOF
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: spendly-secrets
  namespace: spendly
spec:
  secretStoreRef:
    name: aws-secrets-manager
  target:
    name: spendly-app-secrets
  data:
  - secretKey: secret-key
    remoteRef:
      key: spendly/secret-key
EOF
```

## Monitoring and Operations

### Logs

```bash
# View application logs
kubectl logs -n spendly -l app.kubernetes.io/component=application --tail=100 -f

# View specific pod logs
kubectl logs -n spendly <pod-name> -f

# View previous container logs (after crash)
kubectl logs -n spendly <pod-name> --previous

# View logs from all containers in a pod
kubectl logs -n spendly <pod-name> --all-containers

# Save logs to file
kubectl logs -n spendly <pod-name> > app.log
```

### Metrics

```bash
# View resource usage
kubectl top pods -n spendly
kubectl top nodes

# View HPA metrics
kubectl get hpa -n spendly -w

# Describe HPA for details
kubectl describe hpa spendly-app-hpa -n spendly
```

### Health Checks

```bash
# Check pod readiness
kubectl get pods -n spendly

# Port forward for local testing
kubectl port-forward -n spendly svc/spendly-app 8080:80

# Test health endpoint
curl http://localhost:8080/health
```

### Database Operations

```bash
# Access PostgreSQL shell
kubectl exec -it -n spendly spendly-postgres-0 -- psql -U spendly -d spendly

# Backup database
kubectl exec -n spendly spendly-postgres-0 -- pg_dump -U spendly spendly > backup-$(date +%Y%m%d).sql

# Restore database
kubectl exec -i -n spendly spendly-postgres-0 -- psql -U spendly spendly < backup.sql

# Check database size
kubectl exec -n spendly spendly-postgres-0 -- psql -U spendly -d spendly -c "SELECT pg_size_pretty(pg_database_size('spendly'));"
```

### Redis Operations

```bash
# Access Redis CLI
kubectl exec -it -n spendly $(kubectl get pod -n spendly -l app.kubernetes.io/component=cache -o jsonpath='{.items[0].metadata.name}') -- redis-cli -a $(kubectl get secret spendly-redis-secrets -n spendly -o jsonpath='{.data.redis-password}' | base64 -d)

# Check Redis info
kubectl exec -n spendly <redis-pod> -- redis-cli -a <password> INFO

# Flush all data (WARNING: destructive)
kubectl exec -n spendly <redis-pod> -- redis-cli -a <password> FLUSHALL
```

## Troubleshooting

### Pod Not Starting

```bash
# Describe pod to see events
kubectl describe pod -n spendly <pod-name>

# Check logs
kubectl logs -n spendly <pod-name>

# Check resource constraints
kubectl top pod -n spendly <pod-name>

# Check if image can be pulled
kubectl get events -n spendly --sort-by='.lastTimestamp'
```

### Service Not Accessible

```bash
# Check service endpoints
kubectl get endpoints -n spendly

# Test service from within cluster
kubectl run -it --rm debug --image=alpine --restart=Never -n spendly -- sh
apk add curl
curl http://spendly-app:80/health

# Check ingress
kubectl describe ingress -n spendly spendly-ingress
```

### Database Connection Issues

```bash
# Check if PostgreSQL is ready
kubectl exec -n spendly spendly-postgres-0 -- pg_isready

# Test connection from app pod
kubectl exec -n spendly <app-pod> -- env | grep DATABASE_URL
kubectl exec -n spendly <app-pod> -- psql "$DATABASE_URL" -c "SELECT 1"

# Check network policies
kubectl describe networkpolicy -n spendly
```

### Certificate Issues

```bash
# Check cert-manager logs
kubectl logs -n cert-manager -l app=cert-manager

# Check certificate status
kubectl get certificate -n spendly
kubectl describe certificate -n spendly spendly-tls-cert

# Check certificate request
kubectl get certificaterequest -n spendly
kubectl describe certificaterequest -n spendly <request-name>
```

## Scaling

### Manual Scaling

```bash
# Scale application
kubectl scale deployment spendly-app -n spendly --replicas=5

# Verify
kubectl get pods -n spendly -l app.kubernetes.io/component=application
```

### Autoscaling

```bash
# View HPA status
kubectl get hpa -n spendly

# Adjust HPA thresholds
kubectl patch hpa spendly-app-hpa -n spendly -p '{"spec":{"minReplicas":3,"maxReplicas":15}}'

# Test autoscaling with load
kubectl run -it --rm load-generator --image=busybox --restart=Never -n spendly -- /bin/sh -c "while true; do wget -q -O- http://spendly-app; done"
```

## Security

### Security Best Practices

1. **Use non-root containers**: All containers run as non-root users
2. **Read-only root filesystem**: Where possible
3. **Network policies**: Restrict pod-to-pod communication
4. **RBAC**: Limit service account permissions
5. **Pod security standards**: Enforce restricted policy
6. **Secrets encryption**: Enable encryption at rest
7. **Image scanning**: Scan images for vulnerabilities
8. **Regular updates**: Keep images and dependencies updated

### Pod Security Standards

```bash
# Label namespace with security standard
kubectl label namespace spendly pod-security.kubernetes.io/enforce=restricted

# Verify
kubectl get namespace spendly -o yaml
```

### RBAC Configuration

```bash
# Create service account
kubectl apply -f - <<EOF
apiVersion: v1
kind: ServiceAccount
metadata:
  name: spendly-sa
  namespace: spendly
EOF

# View service account
kubectl get serviceaccount -n spendly
```

## Production Checklist

Before going to production, verify:

- [ ] Secrets are properly configured and encrypted
- [ ] Resource limits are set appropriately
- [ ] Persistent storage is configured with backups
- [ ] Health checks are working
- [ ] Monitoring and alerting are configured
- [ ] Network policies are applied
- [ ] TLS certificates are valid
- [ ] Database is using PostgreSQL (not SQLite)
- [ ] Redis persistence is enabled
- [ ] Backups are automated and tested
- [ ] Disaster recovery plan is documented
- [ ] Security scanning is implemented
- [ ] RBAC is configured with least privilege

## Next Steps

- Configure monitoring with Prometheus and Grafana
- Set up centralized logging with ELK or Loki
- Implement CI/CD pipeline
- Configure backup and disaster recovery
- Set up development and staging environments
- Implement blue-green or canary deployments

## Support

For issues and questions:
- GitHub Issues: https://github.com/yourusername/spendly/issues
- Documentation: https://docs.spendly.example.com
- Kubernetes docs: https://kubernetes.io/docs/
