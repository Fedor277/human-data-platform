# Windows PowerShell quick start

Prerequisites: Docker Desktop with Linux containers and Git.

```powershell
Expand-Archive .\human-data-platform.zip -DestinationPath .\human-data-platform
Set-Location .\human-data-platform
Copy-Item .env.example .env
docker compose up --build
```

Open:

- `http://localhost:3000` — web console
- `http://localhost:8000/docs` — API documentation
- `http://localhost:9001` — MinIO console

Demo login:

```text
owner@example.com
ChangeMe123!
```

Useful commands:

```powershell
# Follow logs
docker compose logs -f --tail 200

# Load the larger database seed
docker compose run --rm api python -m app.seed --documents 600 --annotations 1600

# Run backend tests
docker compose run --rm api pytest -q

# Stop and remove local data
docker compose down -v
```
