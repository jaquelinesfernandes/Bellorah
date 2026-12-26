FROM node:22-alpine AS build
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# O Next grava o destino de /api no build: API_URL precisa existir aqui.
ARG API_URL
RUN test -n "$API_URL" || (echo "Defina API_URL" && exit 1)
RUN npm run build && npm prune --omit=dev

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1
COPY --from=build --chown=node:node /app/package.json /app/next.config.ts ./
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/.next ./.next
USER node
CMD ["sh", "-c", "exec node_modules/.bin/next start -p \"${PORT:-3000}\""]
