FROM node:20-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
COPY tsconfig.json ./

RUN npm ci

COPY . .
RUN npm run build

RUN rm -rf node_modules

FROM nginx:alpine AS production

COPY ./infra/nginx.conf /etc/nginx/conf.d/video-studio.conf

COPY --from=build /app/build /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
