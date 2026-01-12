#!/bin/bash
# =============================================================================
# Form Builder - Auto SSL Certificate Generator
# Created: 2026-01-12
# Description: Generates self-signed SSL certificates if they don't exist
# =============================================================================

SSL_DIR="/etc/nginx/ssl"
CERT_FILE="$SSL_DIR/fullchain.pem"
KEY_FILE="$SSL_DIR/privkey.pem"

# Check if certificates already exist
if [ -f "$CERT_FILE" ] && [ -f "$KEY_FILE" ]; then
    echo "✓ SSL certificates already exist"
    exit 0
fi

echo "Generating self-signed SSL certificates..."

# Create SSL directory if it doesn't exist
mkdir -p "$SSL_DIR"

# Generate self-signed certificate
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout "$KEY_FILE" \
    -out "$CERT_FILE" \
    -subj "/C=AU/ST=WA/L=Perth/O=Form Builder/CN=${SSL_HOSTNAME:-localhost}" \
    -addext "subjectAltName=IP:${SSL_IP:-127.0.0.1}" \
    2>/dev/null

# Set proper permissions
chmod 600 "$KEY_FILE"
chmod 644 "$CERT_FILE"

echo "✓ SSL certificates generated"
echo "  Certificate: $CERT_FILE"
echo "  Private Key: $KEY_FILE"
echo ""
echo "Note: This is a self-signed certificate. Browsers will show a warning."
echo "      Click 'Advanced' → 'Proceed' to accept the certificate."
