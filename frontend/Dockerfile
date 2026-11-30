# ---- Stage 1: build the React app (Node and all dev tools) ----
FROM node:26-slim AS build
WORKDIR /app

# Dependency list first, so npm ci stays cached until package files change
COPY package.json package-lock.json ./
RUN npm ci

# Then the source, then the production build (Vite writes it to dist/)
COPY . .
ARG VITE_API_URL=/api/v1
RUN npm run build

# ---- Stage 2: serve only the built files (no Node at all) ----
FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/dist /usr/share/caddy
