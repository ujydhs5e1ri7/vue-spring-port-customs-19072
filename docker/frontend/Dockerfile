FROM node:22-alpine AS frontend-deps

WORKDIR /opt/frontend
COPY workspace/frontend/package.json ./package.json
RUN npm install --no-audit --no-fund

FROM frontend-deps AS frontend-build

ARG VITE_API_BASE_URL=http://backend:8080
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

COPY workspace/frontend/ ./
RUN npx vue-tsc --noEmit && npx vite build --outDir /opt/frontend-dist

FROM nginx:1.27-alpine AS runtime

COPY docker/frontend/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=frontend-build /opt/frontend-dist /usr/share/nginx/html

EXPOSE 80
