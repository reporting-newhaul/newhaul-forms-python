# =============================================================================
# Form Builder - Data Transformation Engine
# Created: 2026-01-07
# Description: 27+ data transformation functions for database actions
# =============================================================================
"""
Data transformation engine for cleaning and formatting form data.

Supports 27+ transformation types across categories:
- String operations (trim, case, slug, etc.)
- Phone/number formatting
- Email/URL validation and normalization
- Date/time operations
- JSON operations
- Custom transformations (replace, prefix, suffix, regex, hash)

Usage:
    from apps.database_actions.transformations import apply_transformation, apply_transformations
    
    # Single transformation
    result = apply_transformation("  HELLO  ", {"type": "trim"})
    
    # Transformation pipeline
    result = apply_transformations("  JOHN@EXAMPLE.COM  ", [
        {"type": "trim"},
        {"type": "lowercase"}
    ])
"""

import re
import json
import hashlib
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


class TransformationError(Exception):
    """Raised when a transformation fails."""
    pass


# =============================================================================
# STRING TRANSFORMATIONS
# =============================================================================

def transform_trim(value: str, config: Dict) -> str:
    """
    Remove leading and trailing whitespace.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: Trimmed string.
    """
    return str(value).strip()


def transform_lowercase(value: str, config: Dict) -> str:
    """
    Convert string to lowercase.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: Lowercase string.
    """
    return str(value).lower()


def transform_uppercase(value: str, config: Dict) -> str:
    """
    Convert string to UPPERCASE.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: Uppercase string.
    """
    return str(value).upper()


def transform_capitalize(value: str, config: Dict) -> str:
    """
    Capitalize first letter of each word.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: Title-cased string.
    """
    return str(value).title()


def transform_title_case(value: str, config: Dict) -> str:
    """
    Smart title casing (handles articles, prepositions).
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: Smart title-cased string.
    """
    # Articles and prepositions that should be lowercase (unless first/last word)
    lowercase_words = {'a', 'an', 'and', 'as', 'at', 'but', 'by', 'for', 'in', 
                      'nor', 'of', 'on', 'or', 'so', 'the', 'to', 'up', 'yet'}
    
    words = str(value).lower().split()
    if not words:
        return value
    
    # First word is always capitalized
    result = [words[0].capitalize()]
    
    # Process middle words
    for word in words[1:-1]:
        if word in lowercase_words:
            result.append(word)
        else:
            result.append(word.capitalize())
    
    # Last word is always capitalized (if exists)
    if len(words) > 1:
        result.append(words[-1].capitalize())
    
    return ' '.join(result)


def transform_slug(value: str, config: Dict) -> str:
    """
    Create URL-safe slug.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: URL-safe slug (lowercase, hyphens).
    """
    # Convert to lowercase
    slug = str(value).lower()
    # Replace spaces and special chars with hyphens
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[\s_]+', '-', slug)
    # Remove leading/trailing hyphens
    slug = slug.strip('-')
    return slug


def transform_remove_spaces(value: str, config: Dict) -> str:
    """
    Remove all spaces from string.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: String without spaces.
    """
    return str(value).replace(' ', '')


def transform_alphanumeric_only(value: str, config: Dict) -> str:
    """
    Keep only letters and numbers, remove special characters.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: Alphanumeric-only string.
    """
    return re.sub(r'[^a-zA-Z0-9]', '', str(value))


def transform_strip_html(value: str, config: Dict) -> str:
    """
    Remove HTML tags from string.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: String without HTML tags.
    """
    # Remove all HTML tags
    clean = re.sub(r'<[^>]+>', '', str(value))
    # Remove extra whitespace
    clean = re.sub(r'\s+', ' ', clean)
    return clean.strip()


def transform_truncate(value: str, config: Dict) -> str:
    """
    Truncate string to max length.
    
    @param value: Input string.
    @param config: Configuration with 'max_length' and optional 'suffix'.
    @return: Truncated string with suffix if exceeded.
    """
    max_length = config.get('max_length', 100)
    suffix = config.get('suffix', '...')
    
    s = str(value)
    if len(s) <= max_length:
        return s
    
    return s[:max_length - len(suffix)] + suffix


# =============================================================================
# PHONE & NUMBER TRANSFORMATIONS
# =============================================================================

def transform_remove_non_numeric(value: str, config: Dict) -> str:
    """
    Keep only digits, remove all other characters.
    
    @param value: Input string.
    @param config: Transformation configuration (unused).
    @return: Numeric-only string.
    """
    return re.sub(r'\D', '', str(value))


def transform_format_phone(value: str, config: Dict) -> str:
    """
    Format phone number according to pattern.
    
    @param value: Input phone number.
    @param config: Configuration with 'format' pattern (### = digits).
    @return: Formatted phone number.
    """
    # Extract only digits
    digits = re.sub(r'\D', '', str(value))
    
    # Get format pattern (default US format)
    pattern = config.get('format', '+1-###-###-####')
    
    # Replace # with digits
    result = ''
    digit_idx = 0
    
    for char in pattern:
        if char == '#':
            if digit_idx < len(digits):
                result += digits[digit_idx]
                digit_idx += 1
            else:
                break
        else:
            result += char
    
    return result


def transform_add_country_code(value: str, config: Dict) -> str:
    """
    Add country code prefix to phone number.
    
    @param value: Input phone number.
    @param config: Configuration with 'country_code' (default +1).
    @return: Phone number with country code.
    """
    digits = re.sub(r'\D', '', str(value))
    country_code = config.get('country_code', '+1')
    
    # Remove leading country code if already present
    if digits.startswith('1') and len(digits) == 11:
        digits = digits[1:]
    
    return f"{country_code}{digits}"


# =============================================================================
# EMAIL & URL TRANSFORMATIONS
# =============================================================================

def transform_validate_email(value: str, config: Dict) -> str:
    """
    Validate and normalize email address.
    
    @param value: Input email.
    @param config: Transformation configuration (unused).
    @return: Normalized email if valid.
    @raises TransformationError: If email is invalid.
    """
    email = str(value).strip().lower()
    
    # Basic email regex validation
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not re.match(pattern, email):
        raise TransformationError(f"Invalid email format: {value}")
    
    return email


def transform_ensure_protocol(value: str, config: Dict) -> str:
    """
    Add protocol (https://) if missing.
    
    @param value: Input URL.
    @param config: Configuration with optional 'protocol' (default https://).
    @return: URL with protocol.
    """
    url = str(value).strip()
    protocol = config.get('protocol', 'https://')
    
    # Check if URL already has protocol
    if not re.match(r'^[a-z]+://', url, re.IGNORECASE):
        url = protocol + url
    
    return url


def transform_remove_protocol(value: str, config: Dict) -> str:
    """
    Remove http:// or https:// from URL.
    
    @param value: Input URL.
    @param config: Transformation configuration (unused).
    @return: URL without protocol.
    """
    url = str(value).strip()
    return re.sub(r'^https?://', '', url, flags=re.IGNORECASE)


def transform_extract_domain(value: str, config: Dict) -> str:
    """
    Extract domain from URL or email.
    
    @param value: Input URL or email.
    @param config: Transformation configuration (unused).
    @return: Domain name.
    """
    s = str(value).strip()
    
    # If it looks like an email
    if '@' in s:
        return s.split('@')[-1]
    
    # If it looks like a URL
    if '://' not in s:
        s = 'http://' + s
    
    parsed = urlparse(s)
    return parsed.netloc


# =============================================================================
# DATE & TIME TRANSFORMATIONS
# =============================================================================

def transform_format_date(value: str, config: Dict) -> str:
    """
    Convert date from one format to another.
    
    @param value: Input date string.
    @param config: Configuration with 'input_format' and 'output_format'.
    @return: Formatted date string.
    """
    input_format = config.get('input_format', '%Y-%m-%d')
    output_format = config.get('output_format', '%Y-%m-%d')
    
    try:
        dt = datetime.strptime(str(value), input_format)
        return dt.strftime(output_format)
    except ValueError as e:
        raise TransformationError(f"Invalid date format: {value} (expected {input_format})")


def transform_parse_date(value: str, config: Dict) -> str:
    """
    Parse various date formats to ISO format.
    
    @param value: Input date string in various formats.
    @param config: Transformation configuration (unused).
    @return: ISO formatted date (YYYY-MM-DD).
    """
    # Try common date formats
    formats = [
        '%Y-%m-%d',           # 2024-12-25
        '%d/%m/%Y',           # 25/12/2024
        '%m/%d/%Y',           # 12/25/2024
        '%d-%m-%Y',           # 25-12-2024
        '%m-%d-%Y',           # 12-25-2024
        '%Y/%m/%d',           # 2024/12/25
        '%b %d, %Y',          # Dec 25, 2024
        '%B %d, %Y',          # December 25, 2024
        '%d %b %Y',           # 25 Dec 2024
        '%d %B %Y',           # 25 December 2024
    ]
    
    s = str(value).strip()
    for fmt in formats:
        try:
            dt = datetime.strptime(s, fmt)
            return dt.strftime('%Y-%m-%d')
        except ValueError:
            continue
    
    raise TransformationError(f"Unable to parse date: {value}")


def transform_add_days(value: str, config: Dict) -> str:
    """
    Add days to a date.
    
    @param value: Input date string (YYYY-MM-DD).
    @param config: Configuration with 'days' to add (can be negative).
    @return: New date in YYYY-MM-DD format.
    """
    days = config.get('days', 0)
    
    try:
        dt = datetime.strptime(str(value), '%Y-%m-%d')
        new_dt = dt + timedelta(days=days)
        return new_dt.strftime('%Y-%m-%d')
    except ValueError as e:
        raise TransformationError(f"Invalid date format: {value} (expected YYYY-MM-DD)")


# =============================================================================
# JSON TRANSFORMATIONS
# =============================================================================

def transform_json_encode(value: Any, config: Dict) -> str:
    """
    Convert value to JSON string.
    
    @param value: Input value (dict, list, etc.).
    @param config: Transformation configuration (unused).
    @return: JSON string.
    """
    try:
        return json.dumps(value)
    except (TypeError, ValueError) as e:
        raise TransformationError(f"Unable to JSON encode: {e}")


def transform_json_extract(value: str, config: Dict) -> Any:
    """
    Extract value from JSON string.
    
    @param value: Input JSON string.
    @param config: Configuration with 'key' to extract.
    @return: Extracted value.
    """
    key = config.get('key')
    if not key:
        raise TransformationError("json_extract requires 'key' in config")
    
    try:
        data = json.loads(str(value))
        # Support nested keys with dot notation (e.g., "user.email")
        keys = key.split('.')
        result = data
        for k in keys:
            result = result[k]
        return result
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise TransformationError(f"Unable to extract '{key}' from JSON: {e}")


# =============================================================================
# CUSTOM TRANSFORMATIONS
# =============================================================================

def transform_replace(value: str, config: Dict) -> str:
    """
    Find and replace text.
    
    @param value: Input string.
    @param config: Configuration with 'find' and 'replace' strings.
    @return: String with replacements.
    """
    find = config.get('find', '')
    replace = config.get('replace', '')
    return str(value).replace(find, replace)


def transform_prefix(value: str, config: Dict) -> str:
    """
    Add prefix to value.
    
    @param value: Input string.
    @param config: Configuration with 'prefix' string.
    @return: Prefixed string.
    """
    prefix = config.get('prefix', '')
    return prefix + str(value)


def transform_suffix(value: str, config: Dict) -> str:
    """
    Add suffix to value.
    
    @param value: Input string.
    @param config: Configuration with 'suffix' string.
    @return: Suffixed string.
    """
    suffix = config.get('suffix', '')
    return str(value) + suffix


def transform_regex_replace(value: str, config: Dict) -> str:
    """
    Replace using regex pattern.
    
    @param value: Input string.
    @param config: Configuration with 'pattern' and 'replacement'.
    @return: String with regex replacements.
    """
    pattern = config.get('pattern')
    replacement = config.get('replacement', '')
    
    if not pattern:
        raise TransformationError("regex_replace requires 'pattern' in config")
    
    try:
        return re.sub(pattern, replacement, str(value))
    except re.error as e:
        raise TransformationError(f"Invalid regex pattern: {e}")


def transform_hash(value: str, config: Dict) -> str:
    """
    Hash value using MD5 or SHA256.
    
    @param value: Input string.
    @param config: Configuration with 'algorithm' (md5 or sha256).
    @return: Hexadecimal hash string.
    """
    algorithm = config.get('algorithm', 'sha256').lower()
    
    s = str(value).encode('utf-8')
    
    if algorithm == 'md5':
        return hashlib.md5(s).hexdigest()
    elif algorithm == 'sha256':
        return hashlib.sha256(s).hexdigest()
    else:
        raise TransformationError(f"Unsupported hash algorithm: {algorithm}")


# =============================================================================
# TRANSFORMATION REGISTRY & PIPELINE
# =============================================================================

# Registry of all available transformations
TRANSFORMATIONS = {
    # String
    'trim': transform_trim,
    'lowercase': transform_lowercase,
    'uppercase': transform_uppercase,
    'capitalize': transform_capitalize,
    'title_case': transform_title_case,
    'slug': transform_slug,
    'remove_spaces': transform_remove_spaces,
    'alphanumeric_only': transform_alphanumeric_only,
    'strip_html': transform_strip_html,
    'truncate': transform_truncate,
    
    # Phone & Number
    'remove_non_numeric': transform_remove_non_numeric,
    'format_phone': transform_format_phone,
    'add_country_code': transform_add_country_code,
    
    # Email & URL
    'validate_email': transform_validate_email,
    'ensure_protocol': transform_ensure_protocol,
    'remove_protocol': transform_remove_protocol,
    'extract_domain': transform_extract_domain,
    
    # Date & Time
    'format_date': transform_format_date,
    'parse_date': transform_parse_date,
    'add_days': transform_add_days,
    
    # JSON
    'json_encode': transform_json_encode,
    'json_extract': transform_json_extract,
    
    # Custom
    'replace': transform_replace,
    'prefix': transform_prefix,
    'suffix': transform_suffix,
    'regex_replace': transform_regex_replace,
    'hash': transform_hash,
}


def apply_transformation(value: Any, transformation: Dict) -> Any:
    """
    Apply a single transformation to a value.
    
    @param value: Input value.
    @param transformation: Transformation config with 'type' and optional params.
    @return: Transformed value.
    @raises TransformationError: If transformation type is unknown or fails.
    """
    transform_type = transformation.get('type')
    
    if not transform_type:
        raise TransformationError("Transformation must have 'type' field")
    
    if transform_type not in TRANSFORMATIONS:
        raise TransformationError(f"Unknown transformation type: {transform_type}")
    
    # Get transformation function
    transform_func = TRANSFORMATIONS[transform_type]
    
    # Apply transformation
    try:
        return transform_func(value, transformation)
    except TransformationError:
        raise
    except Exception as e:
        raise TransformationError(f"Transformation '{transform_type}' failed: {e}")


def apply_transformations(value: Any, transformations: List[Dict]) -> Any:
    """
    Apply a pipeline of transformations to a value.
    
    Transformations are applied in order (pipeline pattern).
    
    @param value: Input value.
    @param transformations: List of transformation configs.
    @return: Final transformed value after all transformations.
    @raises TransformationError: If any transformation fails.
    """
    result = value
    
    for idx, transformation in enumerate(transformations):
        try:
            result = apply_transformation(result, transformation)
        except TransformationError as e:
            raise TransformationError(f"Transformation {idx + 1}/{len(transformations)} failed: {e}")
    
    return result


def get_available_transformations() -> List[Dict]:
    """
    Get list of all available transformation types.
    
    @return: List of transformation metadata dicts.
    """
    return [
        # String
        {'type': 'trim', 'category': 'string', 'description': 'Remove whitespace'},
        {'type': 'lowercase', 'category': 'string', 'description': 'Convert to lowercase'},
        {'type': 'uppercase', 'category': 'string', 'description': 'Convert to UPPERCASE'},
        {'type': 'capitalize', 'category': 'string', 'description': 'Capitalize Each Word'},
        {'type': 'title_case', 'category': 'string', 'description': 'Smart Title Case'},
        {'type': 'slug', 'category': 'string', 'description': 'Create URL-safe slug'},
        {'type': 'remove_spaces', 'category': 'string', 'description': 'Remove all spaces'},
        {'type': 'alphanumeric_only', 'category': 'string', 'description': 'Keep only letters/numbers'},
        {'type': 'strip_html', 'category': 'string', 'description': 'Remove HTML tags'},
        {'type': 'truncate', 'category': 'string', 'description': 'Limit length', 'params': ['max_length', 'suffix']},
        
        # Phone & Number
        {'type': 'remove_non_numeric', 'category': 'phone', 'description': 'Keep only digits'},
        {'type': 'format_phone', 'category': 'phone', 'description': 'Format phone number', 'params': ['format']},
        {'type': 'add_country_code', 'category': 'phone', 'description': 'Add country code', 'params': ['country_code']},
        
        # Email & URL
        {'type': 'validate_email', 'category': 'email', 'description': 'Validate email format'},
        {'type': 'ensure_protocol', 'category': 'url', 'description': 'Add https:// if missing', 'params': ['protocol']},
        {'type': 'remove_protocol', 'category': 'url', 'description': 'Remove http(s)://'},
        {'type': 'extract_domain', 'category': 'url', 'description': 'Extract domain'},
        
        # Date & Time
        {'type': 'format_date', 'category': 'date', 'description': 'Change date format', 'params': ['input_format', 'output_format']},
        {'type': 'parse_date', 'category': 'date', 'description': 'Parse to ISO format'},
        {'type': 'add_days', 'category': 'date', 'description': 'Add/subtract days', 'params': ['days']},
        
        # JSON
        {'type': 'json_encode', 'category': 'json', 'description': 'Convert to JSON string'},
        {'type': 'json_extract', 'category': 'json', 'description': 'Extract JSON value', 'params': ['key']},
        
        # Custom
        {'type': 'replace', 'category': 'custom', 'description': 'Find and replace', 'params': ['find', 'replace']},
        {'type': 'prefix', 'category': 'custom', 'description': 'Add prefix', 'params': ['prefix']},
        {'type': 'suffix', 'category': 'custom', 'description': 'Add suffix', 'params': ['suffix']},
        {'type': 'regex_replace', 'category': 'custom', 'description': 'Regex find/replace', 'params': ['pattern', 'replacement']},
        {'type': 'hash', 'category': 'custom', 'description': 'Hash value (MD5/SHA256)', 'params': ['algorithm']},
    ]

