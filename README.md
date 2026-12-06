# geospatial
Agent-driven geospatial intelligence platform integrating routing, spatial databases, and GIS services to provide intelligent route planning, spatial analysis, and location-based decision support.

## Quick Start Guide

Follow these steps to set up the Australian map data, build the services, run the test suite, and spin up the platform.

### 0. Configure local credentials

From the repository root, copy the tracked template and fill in every value:

```bash
cp docker/.env.example docker/.env
```

Set `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `PGADMIN_DEFAULT_EMAIL`, and `PGADMIN_DEFAULT_PASSWORD` in `docker/.env`. Use your own local database name/user and strong unique passwords. For the database username, password, and name, use URL-safe characters (letters, digits, underscores, or hyphens) because these values are also used in the API connection URL. A randomly generated hexadecimal password works well.

`docker/.env` is Git-ignored. Compose automatically reads it beside the first Compose file, so the existing personal and corporate commands and integration script stay the same. Exported shell variables can override these values. Missing or empty values stop Compose with a setup message. Only `.env.example`, with blank values, should be committed.

Changing these values does not change users/passwords in an already initialized PostgreSQL database or an existing pgAdmin account. For existing installations, use the current values initially, then rotate credentials in the running database/pgAdmin and update the local file together. Back up database data before recreating containers; do not use `down -v` as a credential migration step. Previously committed values remain in Git history, so rotate any real credentials that were exposed.

### 1. Pre-process OSRM Data (Australia)
First, download and process the OpenStreetMap data for Australia. This step requires Docker and might take a few minutes, as it downloads the map file (~1-2GB) and calculates the routing graph.
```bash
bash setup-osrm-au.sh
```

On a corporate network, first place the PEM-encoded `root-ca.crt` and `intermediate-ca.crt` files in the Git-ignored `certs/corporate/` directory, then run:

```bash
bash setup-osrm-au.sh --corp
```

The default command uses curl's normal public CA trust. Corporate mode supplies a temporary bundle of the two local CA files via `--cacert`. Both modes verify TLS certificates; neither disables verification. Corporate mode requires both certificate files, even if map data is already present. When curl uses Windows Schannel, corporate mode adds `--ssl-revoke-best-effort`: missing or offline revocation lists are tolerated, while certificate chain and hostname verification remain enabled. This relaxes revocation checking when status cannot be obtained; it does not accept a certificate known to be revoked. Other TLS backends and default mode are unchanged.

Downloads fail on HTTP errors and are saved to a temporary file before being moved into place. Geofabrik HTTP redirects to `download.geofabrik.de` are upgraded to HTTPS before requesting them; other non-HTTPS redirects are rejected. Redirects are limited to ten requests. Failed or interrupted downloads are cleaned up. Existing nonempty map files are reused; if a previous run of the old script left an incomplete file, move it aside before retrying. The script resolves paths from its own directory and supports Git Bash on Windows.

The script runs curl on the host and OSRM through `docker run`; the Compose corporate override does not configure either operation. Docker image pulls require Docker Desktop/the Docker daemon to trust your corporate CA separately if your network requires it.


### 2. Build the Docker Images
The default Dockerfiles use public CA trust and contain no corporate certificate setup. Volunteers can build and run with just `docker compose -f docker/docker-compose.yml up -d --build` after completing the data, volume, and model setup below.

On a company laptop, use Docker Compose 2.17+ with BuildKit and place your PEM-encoded corporate CA certificates in the Git-ignored `certs/corporate/` directory:

- `root-ca.crt`: corporate root CA.
- `intermediate-ca.crt`: corporate intermediate/inspection CA.

Obtain these files from your company. Both files are required for corporate builds. The override selects separate `Dockerfile.corp` files and supplies the certificate directory as a named build context. Certificates are installed into the images before dependency downloads; they are not runtime mounts. Keep the corporate Dockerfiles' dependency and application steps in sync with the default Dockerfiles when updating them.

Then include the corporate override in every Compose command that builds or starts services:

```bash
docker compose -f docker/docker-compose.yml -f docker/docker-compose-corp.yml build --no-cache
docker volume create ollama_data
docker compose -f docker/docker-compose.yml -f docker/docker-compose-corp.yml up -d ollama
docker compose -f docker/docker-compose.yml -f docker/docker-compose-corp.yml exec ollama ollama pull llama3.1:8b
docker compose -f docker/docker-compose.yml -f docker/docker-compose-corp.yml run --rm agent-api-test
docker compose -f docker/docker-compose.yml -f docker/docker-compose-corp.yml up -d --build
```

The override adds corporate trust to both API images (runtime and test) and Ollama. For a new personal laptop, also create `ollama_data`, start Ollama, and pull the model as shown in step 3 before testing. OSRM data from step 1 is required before starting the full platform.

Build the API and test images using Docker Compose:
```bash
docker compose -f docker/docker-compose.yml build --no-cache
```

### 3. Run the Test Suite
Ensure all components are functioning correctly by running the automated tests:
```bash
docker compose -f docker/docker-compose.yml run --rm agent-api-test
```

> Note: when come cross this error

```bash
$ docker compose -f docker/docker-compose.yml run --rm agent-api-test
[+]  19/19 19/19
 Image postgis/postgis:16-3.4 Pulled                                                                             48.8s
external volume "ollama_data" not found

What's next:
    Debug this Compose error with Gordon Ã¢â€ â€™ docker ai "help me fix this compose error"

$
```

**Fix it as below:**

```bash
# Recreate the volume
docker volume create ollama_data

# Start Ollama
docker compose -f docker/docker-compose.yml up -d ollama

# Download the model configured for this project
docker compose -f docker/docker-compose.yml exec ollama ollama pull llama3.1:8b

# Retry the test suite
docker compose -f docker/docker-compose.yml run --rm agent-api-test
```

### 4. Start the Platform
Spin up the PostGIS database, pgAdmin, OSRM engine, and the Agent API:
```bash
docker compose -f docker/docker-compose.yml up -d
```

You can check the status of your running containers with:
```bash
docker compose -f docker/docker-compose.yml ps
```

### 5. Verify the Routing Engine
Test the OSRM backend by requesting a driving route (e.g., from Melbourne CBD to St Kilda):
```bash
curl "http://localhost:5000/route/v1/driving/144.9631,-37.8136;144.9796,-37.8640?overview=false"
```

## Automated Integration Testing
To verify that the entire platform (Agent API, PostGIS, and OSRM) works seamlessly together, you can run the fully automated local integration test suite. This script will spin up a clean environment, wait for the API to become healthy, execute end-to-end routing queries, and safely tear down the stack when finished. 

```bash
bash run-integration-tests.sh
```

On the company laptop, use `bash run-integration-tests.sh --corp` to apply the corporate override throughout the run.
