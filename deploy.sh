#!/bin/bash
# Деплой Telegram бота на GCP Cloud Run.
# Запуск: PROJECT_ID=your-project BOT_TOKEN=... ALLOWED_CHAT_IDS=-100123 ./deploy.sh
set -euo pipefail

# Налаштування
PROJECT_ID="${PROJECT_ID:?Вкажіть PROJECT_ID вашого GCP-проєкту}"
BOT_TOKEN="${BOT_TOKEN:?Вкажіть BOT_TOKEN від @BotFather}"
ALLOWED_CHAT_IDS="${ALLOWED_CHAT_IDS:-}"   # порожньо = бот працює в будь-якій групі
SERVICE_NAME="${SERVICE_NAME:-antispam-bot}"
REGION="${REGION:-europe-west1}"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

echo "🚀 Деплой Telegram Anti-Spam бота на GCP Cloud Run (проєкт ${PROJECT_ID})"
echo "=================================================="

if ! command -v gcloud &> /dev/null; then
    echo "❌ gcloud CLI не встановлено. Встановіть: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

if [ -z "${ALLOWED_CHAT_IDS}" ]; then
    echo "⚠️  ALLOWED_CHAT_IDS порожній: бот працюватиме в будь-якій групі, куди його додадуть."
fi

# Увімкнення необхідних API
echo "🔧 Увімкнення необхідних API..."
gcloud services enable cloudbuild.googleapis.com run.googleapis.com containerregistry.googleapis.com \
  --project "${PROJECT_ID}"

# Білд Docker образу
echo "🏗️  Збірка Docker образу..."
gcloud builds submit --tag "${IMAGE_NAME}" --project "${PROJECT_ID}"

# Деплой на Cloud Run. Роздільник «;» замість коми, бо в ALLOWED_CHAT_IDS можуть бути коми.
# --no-cpu-throttling: бот працює без вхідних запитів, а за замовчуванням Cloud Run дає CPU лише під час запиту.
# Цей режим вимагає щонайменше 512Mi пам'яті.
echo "☁️  Деплой на Cloud Run..."
gcloud run deploy "${SERVICE_NAME}" \
  --project "${PROJECT_ID}" \
  --image "${IMAGE_NAME}" \
  --platform managed \
  --region "${REGION}" \
  --no-allow-unauthenticated \
  --min-instances 1 \
  --max-instances 1 \
  --no-cpu-throttling \
  --memory 512Mi \
  --cpu 1 \
  --set-env-vars "^;^BOT_TOKEN=${BOT_TOKEN};ALLOWED_CHAT_IDS=${ALLOWED_CHAT_IDS};CAPTCHA_TIMEOUT=${CAPTCHA_TIMEOUT:-120};MAX_ATTEMPTS=${MAX_ATTEMPTS:-3}"

echo ""
echo "✅ Деплой завершено!"
echo "=================================================="
echo "Логи: gcloud run services logs read ${SERVICE_NAME} --region ${REGION} --project ${PROJECT_ID} --limit 50"
