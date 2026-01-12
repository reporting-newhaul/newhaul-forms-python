#!/bin/bash
# =============================================================================
# Form Builder - Nginx Entrypoint with Auto SSL
# Created: 2026-01-12
# Description: Generates SSL certificates and starts nginx
# =============================================================================

set -e

echo "=========================================="
echo "Nginx - Starting with SSL Support"
echo "=========================================="
echo ""

# Generate SSL certificates if they don't exist
/generate-ssl-certs.sh

echo "Starting Nginx..."
echo ""

# Run the original nginx entrypoint
exec /docker-entrypoint.sh "$@"
