FROM node:22-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY . .

# En desarrollo/local las cuentas demo del login están visibles por defecto.
# En producción se construye con `--build-arg VITE_DEMO_LOGIN=false` (ver docker-compose.prod.yml).
ARG VITE_DEMO_LOGIN=true
ENV VITE_DEMO_LOGIN=${VITE_DEMO_LOGIN}
RUN npm run build

# Imagen no privilegiada: nginx escucha en :8080 y corre como usuario sin root.
FROM nginxinc/nginx-unprivileged:1.27-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080

HEALTHCHECK --interval=15s --timeout=5s --retries=5 \
  CMD wget -q -O /dev/null http://127.0.0.1:8080/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
