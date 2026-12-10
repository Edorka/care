# Care public deployment

Namespace `care`, host `care.ai.abscin.de`. Reuses the cluster's existing
Traefik ingress, `letsencrypt` ClusterIssuer, HTTP→HTTPS redirect and
`local-path` StorageClass from the sommebeer deployment.

> This is the demo from the project README. Do not use it with real patient data.

## Prerequisites (one time)

```sh
export KUBECONFIG=~/.kube/sommebeer
kubectl create namespace care
```

Point DNS for `care.ai.abscin.de` at the node IP (`159.173.142.230`) outside Git.
The `letsencrypt` ClusterIssuer uses HTTP-01, so cert-manager cannot issue the
`care-web-tls` certificate until that DNS record resolves. Until then Traefik
serves its default certificate and browsers will warn. Check with:

```sh
kubectl -n care get certificate care-web-tls
```

Create the secrets — no credential value belongs in this repository:

```sh
DB_PASSWORD=$(openssl rand -hex 24)

kubectl -n care create secret generic care-postgres \
  --from-literal=user=care \
  --from-literal=password="$DB_PASSWORD" \
  --from-literal=database=care \
  --from-literal=url="postgresql://care:${DB_PASSWORD}@postgres:5432/care"

kubectl -n care create secret generic care-secrets \
  --from-literal=jwtSecret="$(openssl rand -hex 32)"

kubectl get secret ghcr-pull -n sommebeer -o yaml \
  | sed 's/namespace: sommebeer/namespace: care/' \
  | kubectl apply -f -
```

`care-secrets.jwtSecret` signs access and refresh tokens. Keep it stable across
rollouts so issued tokens stay valid. `care-postgres.url` contains the password,
so it lives only in the Secret and is injected via `secretKeyRef`.

## Build and push the images

Build context is the repository root for both images:

```sh
docker build -f deploy/Dockerfile.api -t ghcr.io/edorka/care-api:v0.1 .
docker build -f deploy/Dockerfile.web -t ghcr.io/edorka/care-web:v0.1 .

docker push ghcr.io/edorka/care-api:v0.1
docker push ghcr.io/edorka/care-web:v0.1
```

`Dockerfile.api` includes `psycopg[binary]`, the PostgreSQL driver SQLAlchemy
needs. `Dockerfile.web` builds the Parcel bundle with `CARE_API_URL=` (empty),
so the browser uses relative paths and nginx reverse-proxies the API
same-origin. No CORS configuration is needed and no `localhost:8000` is baked
into the bundle.

After a new tag, edit the image in `10-api.yaml` / `20-web.yaml` and restart:

```sh
kubectl -n care rollout restart deployment/api deployment/web
```

## Apply

```sh
kubectl apply -f deploy/
kubectl -n care rollout status statefulset/postgres --timeout=180s
kubectl -n care rollout status deployment/api --timeout=180s
kubectl -n care rollout status deployment/web --timeout=180s
kubectl -n care get pods,ingress,certificate
```

The API Deployment waits for PostgreSQL in an init container, then runs
`alembic upgrade head` in a second init container before uvicorn starts. All
state lives in PostgreSQL on the `care-postgres-data` PVC, so data survives pod
restarts.

## Verify

```sh
curl -I https://care.ai.abscin.de/                       # 200, valid certificate
curl -I http://care.ai.abscin.de/                        # 301/302 to https
curl    https://care.ai.abscin.de/clinic/centro/workers  # index.html (SPA fallback)
curl    https://care.ai.abscin.de/openapi.json            # FastAPI schema

kubectl -n care exec statefulset/postgres -- psql -U care -d care -c '\dt'
```

## Rotate the JWT secret

```sh
kubectl -n care create secret generic care-secrets \
  --from-literal=jwtSecret="$(openssl rand -hex 32)" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n care rollout restart deployment/api
```

Rotation invalidates all issued tokens; users sign in again. Rotating the
database password requires updating `care-postgres` (all four keys) and
restarting both the StatefulSet and the API Deployment.

## Shortcuts

- `shortcut:` PostgreSQL runs in-cluster on the `local-path` StorageClass, not
  a managed service. No managed database is available on this single-node k3s
  cluster. Upgrade before production workloads.
- `shortcut:` no encryption at rest on the `local-path` volume, no backups and
  no retention schedule. Resolve before storing real health data. Encryption in
  transit is provided by the Traefik TLS certificate.
- `shortcut:` no mTLS for web→api or api→postgres traffic inside the cluster;
  acceptable for a single-node demo, upgrade before a multi-node deployment.
- `shortcut:` egress is unrestricted (DNS and registry pulls). NetworkPolicies
  only restrict ingress.
- `shortcut:` a shell `pg_isready` retry loop waits for PostgreSQL; k3s has no
  built-in dependency ordering primitive.
