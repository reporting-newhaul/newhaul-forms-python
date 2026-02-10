/* =============================================================================
   Form Builder UI Kit - Core JavaScript
   Essential JavaScript functions and utilities
   ============================================================================= */

// CSRF token for AJAX requests
const CSRF_TOKEN = document.querySelector('meta[name="csrf-token"]')?.content;

// Clean up old localStorage tokens (migrated to sessionStorage)
if (localStorage.getItem('access_token') || localStorage.getItem('refresh_token')) {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
}

/**
 * Get JWT token from sessionStorage (clears on browser close)
 * @returns {string|null} JWT access token
 */
function getAuthToken() {
    return sessionStorage.getItem('access_token');
}

/**
 * Set auth headers for fetch requests
 * @returns {Object} Headers object with auth token and CSRF
 */
function authHeaders() {
    const token = getAuthToken();
    return {
        'Content-Type': 'application/json',
        'Authorization': token ? `Bearer ${token}` : '',
        'X-CSRFToken': CSRF_TOKEN || ''
    };
}

/**
 * API helper with automatic token refresh
 * @param {string} endpoint - API endpoint (with or without leading slash)
 * @param {Object} options - Fetch options
 * @param {boolean} isRetry - Internal flag for retry logic
 * @returns {Promise<Object>} API response data
 */
async function api(endpoint, options = {}, isRetry = false) {
    const url = endpoint.startsWith('/') ? endpoint : `/api/${endpoint}`;
    const response = await fetch(url, {
        ...options,
        headers: {
            ...authHeaders(),
            ...options.headers
        }
    });
    
    if (response.status === 401 && !isRetry) {
        // Try to refresh the token
        const refreshToken = sessionStorage.getItem('refresh_token');
        if (refreshToken) {
            try {
                const refreshResponse = await fetch('/api/auth/refresh/', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ refresh_token: refreshToken })
                });
                
                if (refreshResponse.ok) {
                    const refreshData = await refreshResponse.json();
                    sessionStorage.setItem('access_token', refreshData.data.access_token);
                    if (refreshData.data.refresh_token) {
                        sessionStorage.setItem('refresh_token', refreshData.data.refresh_token);
                    }
                    // Retry the original request
                    return api(endpoint, options, true);
                }
            } catch (e) {
                // Refresh failed, fall through to redirect
            }
        }
        
        // Token refresh failed, clear tokens and redirect to login
        sessionStorage.removeItem('access_token');
        sessionStorage.removeItem('refresh_token');
        
        // Show notification
        if (typeof showToast === 'function') {
            showToast('Your session has expired. Please log in again.', 'warning');
        }
        
        // Redirect to login with current page as next parameter
        const currentUrl = window.location.pathname + window.location.search;
        setTimeout(() => {
            window.location.href = `/login/?next=${encodeURIComponent(currentUrl)}`;
        }, 1000);
        return;
    }
    
    // Handle 204 No Content (e.g., DELETE responses)
    if (response.status === 204) {
        return { success: true };
    }
    
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || 'An error occurred');
    }
    return data;
}

/**
 * Show toast notification
 * @param {string} message - Notification message
 * @param {string} type - Type: success, error, warning, info
 * @param {number} duration - Duration in milliseconds (default: 5000)
 */
function showToast(message, type = 'info', duration = 5000) {
    const container = document.getElementById('toast-container');
    if (!container) {
        console.warn('Toast container not found in DOM');
        return;
    }
    
    const colors = {
        success: 'bg-green-500',
        error: 'bg-red-500',
        warning: 'bg-yellow-500',
        info: 'bg-blue-500'
    };
    
    const icons = {
        success: '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>',
        error: '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>',
        warning: '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>',
        info: '<svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>'
    };
    
    const toast = document.createElement('div');
    toast.className = `${colors[type]} text-white px-4 py-3 rounded-lg shadow-lg flex items-center gap-3 animate-slide-in min-w-[300px]`;
    toast.innerHTML = `
        ${icons[type]}
        <span class="flex-1">${message}</span>
        <button onclick="this.parentElement.remove()" class="ml-2 hover:opacity-75 text-white">
            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
        </button>
    `;
    
    container.appendChild(toast);
    setTimeout(() => toast.remove(), duration);
}

/**
 * Logout function
 * Clears tokens and redirects to logout page
 */
function logout() {
    // Clear JWT tokens from sessionStorage
    sessionStorage.removeItem('access_token');
    sessionStorage.removeItem('refresh_token');
    
    // Redirect to Django logout URL (handles session logout)
    window.location.href = '/logout/';
}

/**
 * Format date relative to now (e.g., "2 days ago")
 * @param {string|Date} dateStr - Date string or Date object
 * @returns {string} Formatted relative date
 */
function formatRelativeDate(dateStr) {
    const date = new Date(dateStr);
    const now = new Date();
    const diffMs = now - date;
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
    
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    if (diffDays < 7) return `${diffDays} days ago`;
    if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`;
    if (diffDays < 365) return `${Math.floor(diffDays / 30)} months ago`;
    return `${Math.floor(diffDays / 365)} years ago`;
}

/**
 * Format number with commas (e.g., 1000 -> 1,000)
 * @param {number} num - Number to format
 * @returns {string} Formatted number
 */
function formatNumber(num) {
    return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

/**
 * Debounce function to limit function calls
 * @param {Function} func - Function to debounce
 * @param {number} wait - Wait time in milliseconds
 * @returns {Function} Debounced function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Copy text to clipboard
 * @param {string} text - Text to copy
 */
async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        showToast('Copied to clipboard!', 'success');
    } catch (err) {
        showToast('Failed to copy to clipboard', 'error');
    }
}

/**
 * Confirm dialog with custom message
 * @param {string} message - Confirmation message
 * @returns {Promise<boolean>} True if confirmed
 */
function confirmDialog(message) {
    return new Promise((resolve) => {
        const confirmed = confirm(message);
        resolve(confirmed);
    });
}

// Initialize tooltips (if you add a tooltip library later)
document.addEventListener('DOMContentLoaded', () => {
    console.log('UI Kit loaded successfully');
});

// Export functions for use in other scripts
window.uiKit = {
    api,
    showToast,
    logout,
    getAuthToken,
    authHeaders,
    formatRelativeDate,
    formatNumber,
    debounce,
    copyToClipboard,
    confirmDialog
};
