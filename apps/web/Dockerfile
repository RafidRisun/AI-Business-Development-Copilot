FROM node:24-bookworm-slim AS dependencies
WORKDIR /srv/web
ENV NEXT_TELEMETRY_DISABLED=1
COPY package*.json ./
RUN npm ci --no-audit --no-fund && chown node:node /srv/web

FROM dependencies AS browser
RUN npx playwright install --with-deps --only-shell chromium

FROM dependencies AS app
COPY --chown=node:node . .
USER node
RUN npm run build
CMD ["npm","start"]

FROM browser AS test
COPY --from=app /srv/web/.next .next
COPY . .
CMD ["npm","start"]
