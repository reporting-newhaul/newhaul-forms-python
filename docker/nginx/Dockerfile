# =============================================================================
# Form Builder - Nginx Dockerfile
# Updated: 2026-02-09
# Description: Nginx reverse proxy with custom config for form-builder
# =============================================================================

FROM nginx:alpine

# Remove default config
RUN rm /etc/nginx/conf.d/default.conf

# Copy custom nginx configuration
COPY nginx.conf /etc/nginx/nginx.conf
COPY conf.d/default.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
