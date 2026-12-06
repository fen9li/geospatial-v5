#!/bin/bash
set -e

export PGUSER="$POSTGRES_USER"

# Run cleanup and install extensions into both template and target database
for DB in template_postgis "$POSTGRES_DB"; do
    echo "Cleaning up US TIGER schemas and loading AU-grade PostGIS extensions into $DB"

    psql -v ON_ERROR_STOP=1 \
        --username "$POSTGRES_USER" \
        --dbname "$DB" <<-EOSQL
        -- Drop default US data created by the official image
        DROP SCHEMA IF EXISTS tiger CASCADE;
        DROP SCHEMA IF EXISTS topology CASCADE;

        -- Ensure required extensions are available
        CREATE EXTENSION IF NOT EXISTS postgis;
        CREATE EXTENSION IF NOT EXISTS postgis_topology;
        CREATE EXTENSION IF NOT EXISTS postgis_raster;
        CREATE EXTENSION IF NOT EXISTS fuzzystrmatch;
        CREATE EXTENSION IF NOT EXISTS address_standardizer;
EOSQL
done
