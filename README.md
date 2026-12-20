# backend-cloud – Digi Vincent Backend 2 (Azure VM + Docker + CI/CD)

EE471 Mini Project 4. The **cloud backend** of the *Digi Vincent* Flutter app: a small Django
image API that runs in a Docker container on an Azure Linux VM. The app's **colorize** button
sends the painted image here.

```
                 ┌──────────────── laptop (LAN) ───────────────┐
 Flutter app ───►│ Backend 1  :5000  SmolLM2 chat + sd-turbo    │  (backend-local repo)
   (phone)       └─────────────────────────────────────────────┘
       │          ┌──────────── Azure VM (Ubuntu 24.04, B1s) ────┐
       └─────────►│ Docker: backend-cloud  :8000                 │  (this repo)
                  │   gunicorn ─► Django ─► Pillow               │
                  └──────────────────────────────────────────────┘
```

Related repos: [backend-local](https://github.com/ozeryilmaz0/backend-local) ·
[digi-vincent-flutter](https://github.com/ozeryilmaz0/digi-vincent-flutter)

## Endpoints

The image can be sent as **multipart** field `image` or as **JSON** `{"image_base64": "..."}`.
Both `/path` and `/path/` work (no APPEND_SLASH redirects). Invalid or missing images → `400 {"error": "..."}`.

| Method | Path | Response |
|---|---|---|
| GET | `/health/` | `{"status": "ok", "service": "backend-cloud"}` |
| GET | `/version/` | `{"app": "backend-cloud", "version": "1.1.0"}` (from the `VERSION` file) |
| POST | `/get/resolution` | `{"width": 512, "height": 512, "format": "PNG", "mode": "RGB", "size_bytes": 420301}` |
| POST | `/convert/grayscale` | `image/png` (grayscale, mode `L`); with `Accept: application/json` → `{"image_base64", "width", "height", "mode"}` |

### curl examples

```bash
VM=http://VM_IP:8000
curl $VM/version/
curl -F "image=@painting.png" $VM/get/resolution
curl -F "image=@painting.png" $VM/convert/grayscale -o gray.png
curl -H "Content-Type: application/json" -H "Accept: application/json" \
     -d "{\"image_base64\": \"$(base64 -w0 painting.png)\"}" $VM/convert/grayscale
```

Every request appears in the container log (`docker logs -f backend-cloud`):

```
2026-12-20 12:01:10 [resolution] 512x512 PNG RGB, 410 KB from 85.105.x.x
[20/Dec/2026:12:01:10 +0000] [access] 85.105.x.x "POST /get/resolution HTTP/1.1" 200 93 bytes 21ms
2026-12-20 12:01:25 [grayscale] 512x512 PNG -> PNG L, 160 KB from 85.105.x.x
```

## Run locally

```bash
pip install -r requirements.txt
python manage.py test            # Django tests
docker build -t backend-cloud . && docker run --rm -p 8000:8000 backend-cloud
```

## CI/CD (GitHub Actions)

| Workflow | File | Trigger | What it does |
|---|---|---|---|
| **CI Linting** | `.github/workflows/ci_linting.yaml` | pull request → `main` | `ruff check`, `ruff format --check`, `pre-commit run --all-files`, Django tests |
| **CI Semantic Versioning** | `.github/workflows/ci_version.yaml` | push → `main` (PR merge) | `semantic-release` reads Conventional Commits, writes `CHANGELOG.md` and `VERSION` (via `publish/bump_version.py`), commits `chore(release): X.Y.Z [skip ci]`, tags `vX.Y.Z` and creates a GitHub Release |
| **CD Cloud VM** | `.github/workflows/cd_cloud.yaml` | `workflow_run`: CI Semantic Versioning succeeded on `main` | copies the repo to the VM over SSH, `docker build -t backend-cloud:<VERSION>`, replaces the container (`--restart unless-stopped -p 8000:8000`), checks `GET /version/` |

Version history (Semantic Versioning, `feat:` → minor):

| Commit | Release |
|---|---|
| `chore: initial backend-cloud skeleton with CI/CD` | none (0.0.0, deployed) |
| `feat: add image resolution endpoint` | **v1.0.0** |
| `feat: add grayscale conversion endpoint` | **v1.1.0** |

Repository secrets: `GH_TOKEN` (semantic-release), `VM_HOST`, `VM_USER`, `VM_SSH_KEY` (deploy).

## Azure VM setup (Azure CLI)

```powershell
az group create -n ee471-mp4-rg -l <region>
az vm create -g ee471-mp4-rg -n backend-cloud-vm --image Ubuntu2404 --size Standard_B1s `
  --admin-username azureuser --ssh-key-values ~/.ssh/ee471_vm.pub `
  --public-ip-sku Standard --custom-data cloud-init.yaml
az vm open-port -g ee471-mp4-rg -n backend-cloud-vm --port 8000 --priority 1010
az vm auto-shutdown -g ee471-mp4-rg -n backend-cloud-vm --time 2300
```

`cloud-init.yaml` installs `docker.io` and adds `azureuser` to the `docker` group.
SSH (port 22) accepts keys only.

**Delete everything when done** (stops all costs):

```powershell
az group delete -n ee471-mp4-rg --yes --no-wait
```
