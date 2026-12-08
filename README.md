# log-triage-gcp

A small FastAPI service that classifies failure log lines (timeout, assertion, connection, resource, crash),
deployed to **Google Cloud Run** with everything defined as code.

```
GitHub push ──► GitHub Actions ──(OIDC, no keys)──► GCP
                 test → build → push → deploy        Artifact Registry ──► Cloud Run ──► /health /triage /metrics
                                                      Cloud Monitoring: uptime check + alert policy
```

- **App:** FastAPI, Prometheus metrics at `/metrics`, pytest tests, non-root Docker image
- **Infra (Terraform):** Artifact Registry, Cloud Run, runtime + deployer service accounts,
  Workload Identity Federation limited to this repo, uptime check and alert policy
- **CI/CD (GitHub Actions):** ruff + pytest on every PR; on `main` build, push, deploy, smoke test

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q && ruff check .
uvicorn app.main:app --reload
curl -s localhost:8000/triage -H 'content-type: application/json' \
  -d '{"lines":["request timed out","Segmentation fault","ok"]}'
```

## Deploy

Prerequisites: a GCP project with billing linked (free trial credits count), `gcloud`, `terraform`, a GitHub repo.
Set a **budget alert** (Billing > Budgets) before creating anything.

```bash
gcloud auth login && gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID

cd terraform
cp terraform.tfvars.example terraform.tfvars   # edit project_id and github_repo
terraform init && terraform plan && terraform apply
terraform output
```

In GitHub: Settings > Secrets and variables > Actions > **Variables**, add:

| Variable | Value |
|---|---|
| `GCP_PROJECT_ID` | your project ID |
| `GCP_WIF_PROVIDER` | `terraform output GCP_WIF_PROVIDER` |
| `GCP_DEPLOYER_SA` | `terraform output GCP_DEPLOYER_SA` |

Push to `main`; the pipeline deploys. Check with `curl "$(terraform output -raw service_url)/health"`.

Tear down when done: `terraform destroy`.

## Design notes (talking points for interviews)

- **No long-lived keys:** GitHub authenticates through OIDC and impersonates a deployer service account;
  the provider only trusts this repository.
- **Least privilege:** the deployer can push to one registry, deploy Cloud Run and act as the runtime account only.
- **Terraform vs pipeline ownership:** Terraform owns infrastructure, the pipeline owns the image
  (`ignore_changes` on the image), so applies never roll back a deploy.
- **Scale to zero:** min instances 0, max 2, so idle cost is close to nothing.
- **Observability:** Prometheus-format app metrics plus a Cloud Monitoring uptime check and alert policy.

## Roadmap

- Remote Terraform state in a GCS bucket
- Notification channel for the alert policy
- Request latency histogram and a dashboard
- Staging environment and a manual approval before production
