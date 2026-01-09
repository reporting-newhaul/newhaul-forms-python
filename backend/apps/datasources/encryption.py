# =============================================================================
# Form Builder - Credential Encryption
# Created: 2025-12-23
# Description: Fernet-based encryption for database credentials
# =============================================================================
"""
Encryption utilities for securing database credentials.

Uses Fernet symmetric encryption from the cryptography library.
The encryption key is stored in environment variables and should
NEVER be committed to version control.
"""

import base64
import logging
from typing import Optional

from django.conf import settings

logger = logging.getLogger(__name__)

# Lazy-loaded Fernet instance
_fernet = None


def _get_fernet():
    """
    Get or create the Fernet encryption instance.
    
    @return: Fernet instance configured with the encryption key.
    @raises: ValueError if DATASOURCE_ENCRYPTION_KEY is not configured.
    """
    global _fernet
    
    if _fernet is None:
        from cryptography.fernet import Fernet
        
        key = getattr(settings, 'DATASOURCE_ENCRYPTION_KEY', None)
        
        if not key:
            # Generate a warning but use a default for development
            logger.warning(
                "DATASOURCE_ENCRYPTION_KEY not set! Using insecure default. "
                "Set this in production!"
            )
            # This is NOT secure - only for development convenience
            key = 'ZmVybmV0LWtleS1mb3ItZGV2LW9ubHktbm90LXNlY3VyZQ=='
        
        # Ensure key is properly formatted
        try:
            # If key is a string, encode it
            if isinstance(key, str):
                # Check if it's already base64
                try:
                    base64.urlsafe_b64decode(key)
                    key_bytes = key.encode()
                except Exception:
                    # Not base64, use as password to derive key
                    key_bytes = base64.urlsafe_b64encode(key.ljust(32)[:32].encode())
            else:
                key_bytes = key
            
            _fernet = Fernet(key_bytes)
        except Exception as e:
            logger.error(f"Failed to initialize Fernet: {e}")
            raise ValueError(
                "Invalid DATASOURCE_ENCRYPTION_KEY. Generate one with: "
                "python -c \"from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())\""
            )
    
    return _fernet


def encrypt_credential(plaintext: str) -> str:
    """
    Encrypt a credential for secure storage.
    
    @param plaintext: The credential to encrypt (e.g., database password).
    @return: Encrypted credential as a base64-encoded string.
    """
    if not plaintext:
        return ''
    
    try:
        fernet = _get_fernet()
        encrypted = fernet.encrypt(plaintext.encode())
        return encrypted.decode()
    except Exception as e:
        logger.error(f"Encryption failed: {e}")
        raise ValueError("Failed to encrypt credential")


def decrypt_credential(encrypted: str) -> str:
    """
    Decrypt a stored credential.
    
    @param encrypted: The encrypted credential (base64-encoded).
    @return: Decrypted plaintext credential.
    """
    if not encrypted:
        return ''
    
    try:
        fernet = _get_fernet()
        decrypted = fernet.decrypt(encrypted.encode())
        return decrypted.decode()
    except Exception as e:
        logger.error(f"Decryption failed: {e}")
        raise ValueError("Failed to decrypt credential - key may have changed")


def generate_encryption_key() -> str:
    """
    Generate a new Fernet encryption key.
    
    Call this once to generate a key for your environment.
    Store the result in DATASOURCE_ENCRYPTION_KEY setting.
    
    @return: New base64-encoded Fernet key.
    """
    from cryptography.fernet import Fernet
    return Fernet.generate_key().decode()


def is_encrypted(value: str) -> bool:
    """
    Check if a value appears to be Fernet-encrypted.
    
    @param value: String to check.
    @return: True if value looks like a Fernet token.
    """
    if not value or len(value) < 100:
        return False
    
    try:
        # Fernet tokens are base64-encoded and start with 'gAAAAA'
        return value.startswith('gAAAAA')
    except Exception:
        return False

