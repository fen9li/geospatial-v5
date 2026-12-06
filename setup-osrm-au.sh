#!/bin/bash
set -euo pipefail

CORPORATE=false
case "${1:-}" in
    "") ;;
    --corp) CORPORATE=true ;;
    *) echo "Usage: bash setup-osrm-au.sh [--corp]" >&2; exit 2 ;;
esac
if [[ $# -gt 1 ]]; then
    echo "Usage: bash setup-osrm-au.sh [--corp]" >&2
    exit 2
fi

# Resolve data and certificates relative to this script, regardless of the caller.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

CA_BUNDLE=""
DOWNLOAD_TEMP=""
cleanup() {
    if [[ -n "$CA_BUNDLE" ]]; then rm -f -- "$CA_BUNDLE"; fi
    if [[ -n "$DOWNLOAD_TEMP" ]]; then rm -f -- "$DOWNLOAD_TEMP"; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

CURL_ARGS=(--fail --show-error --proto '=https' --proto-redir '=https')
if [[ "$CORPORATE" == true ]]; then
    for cert in certs/corporate/root-ca.crt certs/corporate/intermediate-ca.crt; do
        if [[ ! -s "$cert" ]]; then
            echo "Missing or empty corporate CA certificate: $cert" >&2
            exit 1
        fi
    done
    CA_BUNDLE="$(mktemp)"
    cat certs/corporate/root-ca.crt > "$CA_BUNDLE"
    printf '\n' >> "$CA_BUNDLE"
    cat certs/corporate/intermediate-ca.crt >> "$CA_BUNDLE"
    CURL_CA_BUNDLE_PATH="$CA_BUNDLE"
    # Windows curl cannot resolve MSYS /tmp paths when path conversion is disabled.
    if [[ "$OSTYPE" == "msys"* || "$OSTYPE" == "cygwin"* ]]; then
        CURL_CA_BUNDLE_PATH="$(cygpath -m "$CA_BUNDLE")"
    fi
    CURL_ARGS+=(--cacert "$CURL_CA_BUNDLE_PATH")
    # Schannel may lack reachable revocation lists on corporate networks.
    CURL_VERSION="$(curl --version)"
    if [[ "$CURL_VERSION" == *Schannel* ]]; then
        CURL_ARGS+=(--ssl-revoke-best-effort)
    fi
fi

# Prevent Git Bash (MinGW/Cygwin) on Windows from mangling Linux container paths
if [[ "$OSTYPE" == "msys"* || "$OSTYPE" == "cygwin"* ]]; then
    export MSYS_NO_PATHCONV=1
fi

# Define variables based on your existing data
DATA_DIR="./data/osm"
PBF_FILE="australia-latest.osm.pbf"
OSRM_FILE="australia-latest.osrm"
PROFILE="car.lua"
DOWNLOAD_URL="https://download.geofabrik.de/australia-oceania/australia/australia-latest.osm.pbf"

# Step 1: Directory Preparation
mkdir -p "${DATA_DIR}"

# Step 2: Smart Map Downloading
echo "Checking for map data..."
if [ ! -s "${DATA_DIR}/${PBF_FILE}" ]; then
    echo "Map data not found locally. Downloading from Geofabrik (~1-2GB)..."
    DOWNLOAD_TEMP="$(mktemp "${DATA_DIR}/${PBF_FILE}.part.XXXXXX")"
    CURRENT_URL="$DOWNLOAD_URL"
    for ((redirect_count=0; redirect_count<10; redirect_count++)); do
        REDIRECT_URL="$(curl "${CURL_ARGS[@]}" --output "$DOWNLOAD_TEMP" \
            --write-out '%{redirect_url}' "$CURRENT_URL")"
        if [[ -z "$REDIRECT_URL" ]]; then break; fi
        # Geofabrik publishes some redirects as HTTP; request the same host over HTTPS.
        if [[ "$REDIRECT_URL" == http://download.geofabrik.de/* ]]; then
            REDIRECT_URL="https://${REDIRECT_URL#http://}"
        fi
        if [[ "$REDIRECT_URL" != https://* ]]; then
            echo "Refusing non-HTTPS redirect: $REDIRECT_URL" >&2
            exit 1
        fi
        CURRENT_URL="$REDIRECT_URL"
    done
    if [[ -n "$REDIRECT_URL" ]]; then
        echo "Too many redirects while downloading map data." >&2
        exit 1
    fi
    if [[ ! -s "$DOWNLOAD_TEMP" ]]; then
        echo "Map download was empty; preprocessing cancelled." >&2
        exit 1
    fi
    mv -- "$DOWNLOAD_TEMP" "${DATA_DIR}/${PBF_FILE}"
    DOWNLOAD_TEMP=""
else
    echo "Map data already exists locally. Skipping download."
fi

echo "Starting OSRM Data Pre-processing for Australia..."

# Step 3.1: Extract
echo "Extracting map data (this parses the map and applies the car profile)..."
docker run --rm -v "${PWD}/data/osm:/data" osrm/osrm-backend osrm-extract -p /opt/${PROFILE} /data/${PBF_FILE}

# Step 3.2: Partition
echo "Partitioning the graph (recursively dividing into cells for MLD)..."
docker run --rm -v "${PWD}/data/osm:/data" osrm/osrm-backend osrm-partition /data/${OSRM_FILE}

# Step 3.3: Customize
echo "Customizing cell weights (calculating travel times and distances)..."
docker run --rm -v "${PWD}/data/osm:/data" osrm/osrm-backend osrm-customize /data/${OSRM_FILE}

echo "OSRM preprocessing complete."
if [[ "$CORPORATE" == true ]]; then
    echo "Start services: docker compose -f docker/docker-compose.yml -f docker/docker-compose-corp.yml up -d --build"
else
    echo "Start services: docker compose -f docker/docker-compose.yml up -d --build"
fi
