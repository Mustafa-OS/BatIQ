# BatIQ web app. Build from the repository root:
#   docker build -f infra/docker/web.Dockerfile --build-arg NEXT_PUBLIC_API_URL=http://localhost:8100 -t batiq-web .
FROM node:22-slim

WORKDIR /app
COPY package.json package-lock.json ./
COPY apps/web/package.json apps/web/
COPY packages/contracts/package.json packages/contracts/
RUN npm ci

COPY packages/contracts packages/contracts
COPY apps/web apps/web

# Baked into the client bundle: the API URL as seen from the viewer's browser.
ARG NEXT_PUBLIC_API_URL=http://localhost:8100
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL} \
    NEXT_TELEMETRY_DISABLED=1
RUN npm run build -w web && chown -R node:node /app/apps/web/.next

EXPOSE 3000
USER node
CMD ["npm", "run", "start", "-w", "web", "--", "-H", "0.0.0.0", "-p", "3000"]
