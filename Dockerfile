FROM node:24-bookworm-slim AS web
WORKDIR /src
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY game.py db.py server.py ./
COPY migrations migrations
COPY --from=web /src/dist ./dist
USER 10001
CMD ["sh","-c","exec python -m uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --ws-max-size 4096 --no-access-log"]
