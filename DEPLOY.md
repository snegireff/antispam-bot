# 🚀 Деплой на Google Cloud Platform (GCP)

Інструкція по деплою Telegram Anti-Spam бота на GCP Cloud Run.

## 📋 Передумови

1. **Google Cloud Account** з активним проєктом `YOUR_PROJECT_ID`
2. **gcloud CLI** встановлено ([інструкція](https://cloud.google.com/sdk/docs/install))
3. **Telegram Bot Token** від @BotFather
4. **Білінг увімкнено** на проєкті (Cloud Run потребує активного білінгу)

## 🔧 Крок 1: Встановлення gcloud CLI

Якщо ще не встановлено:

### macOS:
```bash
brew install google-cloud-sdk
```

### Linux:
```bash
curl https://sdk.cloud.google.com | bash
exec -l $SHELL
```

### Windows:
Завантажте інсталятор: https://cloud.google.com/sdk/docs/install

## 🔑 Крок 2: Авторизація

```bash
# Авторизуйтесь в GCP
gcloud auth login

# Встановіть проєкт
gcloud config set project YOUR_PROJECT_ID

# Перевірте чи правильний проєкт
gcloud config get-value project
```

## 🎯 Крок 3: Підготовка середовища

Створіть файл `.env` з вашим Bot Token:

```bash
cp .env.example .env
```

Відредагуйте `.env`:
```env
BOT_TOKEN=ваш_токен_від_BotFather
CAPTCHA_TIMEOUT=120
MAX_ATTEMPTS=3
```

## 🚀 Крок 4: Деплой (Автоматичний)

Використайте готовий скрипт:

```bash
# Експортуйте змінні середовища
export BOT_TOKEN="ваш_токен_тут"
export CAPTCHA_TIMEOUT=120
export MAX_ATTEMPTS=3

# Запустіть деплой
./deploy.sh
```

## 🛠️ Крок 5: Деплой (Ручний)

Якщо хочете деплоїти вручну:

### 1. Увімкніть необхідні API:
```bash
gcloud services enable cloudbuild.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable containerregistry.googleapis.com
```

### 2. Зберіть Docker образ:
```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/antispam-bot
```

### 3. Задеплойте на Cloud Run:
```bash
gcloud run deploy antispam-bot \
  --image gcr.io/YOUR_PROJECT_ID/antispam-bot \
  --platform managed \
  --region europe-west1 \
  --no-allow-unauthenticated \
  --min-instances 1 \
  --max-instances 1 \
  --memory 512Mi \
  --cpu 1 \
  --set-env-vars "^;^BOT_TOKEN=ваш_токен;ALLOWED_CHAT_IDS=-1001234567890;CAPTCHA_TIMEOUT=120;MAX_ATTEMPTS=3"
```

`ALLOWED_CHAT_IDS` обмежує бота вашими групами: з інших він виходить сам. Кілька груп пишіть через кому. Префікс `^;^` міняє роздільник змінних на «;», щоб коми в списку не ламали команду. Простіше: `PROJECT_ID=... BOT_TOKEN=... ALLOWED_CHAT_IDS=... ./deploy.sh`.

## 📊 Крок 6: Перевірка роботи

### Перегляд логів:
```bash
gcloud run logs read antispam-bot --region europe-west1 --limit 50
```

### Перегляд в реальному часі:
```bash
gcloud run logs tail antispam-bot --region europe-west1
```

### Статус сервісу:
```bash
gcloud run services describe antispam-bot --region europe-west1
```

## 🔄 Оновлення бота

Коли вносите зміни в код:

```bash
# Просто запустіть deploy.sh знову
./deploy.sh
```

Або вручну:
```bash
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/antispam-bot
gcloud run deploy antispam-bot --image gcr.io/YOUR_PROJECT_ID/antispam-bot --region europe-west1
```

## 💰 Вартість

**Cloud Run ціноутворення:**
- **CPU:** $0.00002400 за vCPU-секунду
- **Пам'ять:** $0.00000250 за GiB-секунду
- **Запити:** Перші 2 мільйони безкоштовно

**Приблизна вартість для маленького бота:**
- З `min-instances=1`: ~$5-10/місяць
- Без min-instances (не рекомендується для polling-ботів): ~$1-3/місяць

**Безкоштовний тариф GCP:**
- $300 кредиту для нових користувачів (на 90 днів)
- Потім стандартні тарифи

## ⚙️ Налаштування регіону

Рекомендовані регіони для України:

1. **europe-west1** (Бельгія) - за замовчуванням
2. **europe-central2** (Варшава, Польща) - ближче до України
3. **europe-west3** (Франкфурт, Німеччина)

Щоб змінити регіон, відредагуйте `REGION` в `deploy.sh`.

## 🔒 Безпека

**Важливо:**
- ❌ Ніколи не комітьте `.env` файл в Git
- ✅ Використовуйте Secret Manager для токенів (опціонально)
- ✅ Обмежте доступ до GCP проєкту

### Використання Secret Manager (опціонально):

```bash
# Створіть секрет
echo -n "ваш_токен" | gcloud secrets create bot-token --data-file=-

# Деплой з секретом
gcloud run deploy antispam-bot \
  --image gcr.io/YOUR_PROJECT_ID/antispam-bot \
  --update-secrets BOT_TOKEN=bot-token:latest \
  --region europe-west1
```

## 🐛 Troubleshooting

### Помилка: "API not enabled"
```bash
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com
```

### Помилка: "Billing not enabled"
Увімкніть білінг: https://console.cloud.google.com/billing

### Бот не відповідає:
1. Перевірте логи: `gcloud run logs read antispam-bot --region europe-west1`
2. Переконайтесь що `min-instances=1` (бот працює постійно)
3. Перевірте правильність BOT_TOKEN

### Контейнер перезапускається:
- Перевірте що бот не падає при старті
- Подивіться логи для деталей помилки

## 📞 Корисні команди

```bash
# Список всіх сервісів Cloud Run
gcloud run services list

# Видалення сервісу
gcloud run services delete antispam-bot --region europe-west1

# Перегляд використання ресурсів
gcloud run services describe antispam-bot --region europe-west1 --format="value(status.traffic)"

# SSH в контейнер (для дебагу)
gcloud run services proxy antispam-bot --region europe-west1
```

## ✅ Готово!

Ваш бот тепер працює на GCP Cloud Run! 🇺🇦

Для моніторингу перейдіть: https://console.cloud.google.com/run
