FROM node:22-alpine AS build
WORKDIR /app
COPY package.json ./
RUN npm install
COPY index.html vite.config.js ./
COPY src ./src
RUN npm run build

FROM nginx:1.28-alpine
RUN mkdir -p /tmp/nginx/conf.d && chown -R 101:101 /tmp/nginx
COPY nginx-main.conf /etc/nginx/nginx.conf
COPY nginx.conf /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html
ENV API_GATEWAY_HOST=api-gateway \
    NGINX_DNS_RESOLVER=127.0.0.11 \
    NGINX_ENVSUBST_FILTER=^(API_GATEWAY_HOST|NGINX_DNS_RESOLVER)$ \
    NGINX_ENVSUBST_OUTPUT_DIR=/tmp/nginx/conf.d
USER 101:101
EXPOSE 8080
