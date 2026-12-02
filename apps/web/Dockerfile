# Build from the project folder:  docker build -f apps/web/Dockerfile .
FROM node:24-slim AS build
WORKDIR /jnn
RUN corepack enable
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
COPY apps/web/package.json apps/web/
RUN pnpm install --frozen-lockfile --filter web
COPY apps/web apps/web
RUN JNN_STANDALONE=1 NEXT_TELEMETRY_DISABLED=1 pnpm --filter web build

FROM node:24-slim
WORKDIR /jnn
COPY --from=build /jnn/apps/web/.next/standalone ./
COPY --from=build /jnn/apps/web/.next/static apps/web/.next/static
COPY --from=build /jnn/apps/web/public apps/web/public
USER node
ENV NODE_ENV=production HOSTNAME=127.0.0.1 PORT=3000
CMD ["node", "apps/web/server.js"]
