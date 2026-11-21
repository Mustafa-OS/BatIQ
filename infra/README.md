# Infrastructure

Local development does not need anything in this folder — see the root README (`make setup`, `make dev`).

| File | Purpose |
|---|---|
| `docker/api.Dockerfile` | API + analysis worker on `python:3.12-slim` with ffmpeg; downloads the pose model at build time; data in the `/data` volume; runs as a non-root user |
| `docker/web.Dockerfile` | Next.js production build; `NEXT_PUBLIC_API_URL` is a build argument |
| `docker-compose.yml` | Both services on `127.0.0.1:3100` and `:8000`, reading secrets from the root `.env` if present |

```bash
docker compose -f infra/docker-compose.yml up --build
```

**Status: not yet built or run.** Docker was not available on the machine these files were written
on. They follow the same commands as the tested local setup, but expect to fix small issues on first
build (for example MediaPipe wheel availability on your CPU architecture).

## Production checklist

* Terminate TLS in front of both services; set `BATIQ_PUBLIC_BASE_URL` and `BATIQ_CORS_ORIGINS`
  to the public origins and rebuild the web image with the public `NEXT_PUBLIC_API_URL`.
* Set `BATIQ_MEDIA_SIGNING_SECRET` from a secret manager; put AI provider keys there too.
* Use an encrypted volume (or replace `LocalStorage` with an object-storage adapter) and Postgres
  via `BATIQ_DATABASE_URL`.
* Replace `deps.current_user` with real authentication before exposing the service to more than one person.
* Set `BATIQ_RETENTION_DAYS` to match the published privacy notice.
