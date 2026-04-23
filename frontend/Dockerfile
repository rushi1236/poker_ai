# frontend Dockerfile - builds Next.js and runs in production mode
# Next.js 16 requires Node >=20.9.0.
FROM node:20-alpine AS builder
WORKDIR /app
ARG NEXT_PUBLIC_SERVER_URL=http://localhost:8000
ENV NEXT_PUBLIC_SERVER_URL=$NEXT_PUBLIC_SERVER_URL

# copy lockfiles if present for caching
COPY package.json package-lock.json* ./
RUN npm ci --legacy-peer-deps || npm install

COPY . .
RUN npm run build

FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
ARG NEXT_PUBLIC_SERVER_URL=http://localhost:8000
ENV NEXT_PUBLIC_SERVER_URL=$NEXT_PUBLIC_SERVER_URL
COPY --from=builder /app/ ./
EXPOSE 3000
ENV NEXT_TELEMETRY_DISABLED=1
CMD ["npm","start"]
