#!/bin/bash
set -e

# Prevent Git Bash (MinGW/Cygwin) on Windows from mangling Linux container paths
if [[ "$OSTYPE" == "msys"* || "$OSTYPE" == "cygwin"* ]]; then
    export MSYS_NO_PATHCONV=1
fi

# Define variables based on your existing data
DATA_DIR="./data/osm"
PBF_FILE="australia-latest.osm.pbf"
OSRM_FILE="australia-latest.osrm"
PROFILE="car.lua"
DOWNLOAD_URL="https://download.geofabrik.de/australia-oceania/australia-latest.osm.pbf"

# Step 1: Directory Preparation
mkdir -p "${DATA_DIR}"

# Step 2: Smart Map Downloading
echo "Checking for map data..."
if [ ! -f "${DATA_DIR}/${PBF_FILE}" ]; then
    echo "Map data not found locally. Downloading from Geofabrik (~1-2GB)..."
    curl -k -L -o "${DATA_DIR}/${PBF_FILE}" "${DOWNLOAD_URL}"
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

echo "OSRM Pre-processing complete! You can now start the main containers using 'docker compose up -d'."
