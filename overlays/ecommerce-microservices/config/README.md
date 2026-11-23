# Ecommerce Microservices Config

Repo-family environment conventions live in the workspace `.agent/config/environment.sh` helper (sourced by cluster-debugging skills via `$DEV_SSH` instead of hardcoding credentials).

Service runtime configurations and port assignments follow `gitops/docs/PORT_ALLOCATION_STANDARD.md` and `gitops/apps/<service>/overlays/dev/configmap.yaml`.
