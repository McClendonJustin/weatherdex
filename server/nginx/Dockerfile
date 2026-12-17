# The production web server image: builds the React app, then serves it with Nginx.
# Built from the REPO ROOT (see docker-compose.prod.yml: context ".."), because it needs both
# client/ (the React source) and server/nginx/ (the Nginx settings).

# Stage 1: compile the React app into plain files (HTML, JS, CSS). Node is only needed for this step
# and is thrown away afterwards, so the final image contains no Node and no source code.
FROM node:24-alpine AS build
WORKDIR /client
# Install dependencies first so Docker can reuse this layer when only the source changes.
COPY client/package.json client/package-lock.json ./
RUN npm ci
COPY client/ ./
RUN npm run build

# Stage 2: Nginx serves the compiled files. The site settings are copied in too, so the image always
# carries the exact config it was built with (a mounted single file can silently go stale when git
# replaces it, so we don't mount it).
FROM nginx:alpine
COPY --from=build /client/dist /usr/share/nginx/html
COPY server/nginx/default.conf /etc/nginx/conf.d/default.conf
