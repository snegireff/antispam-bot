# 🇺🇦 Telegram Anti-Spam Bot з україноцентрічною CAPTCHA

Telegram бот для захисту групових чатів від спаму та ботів за допомогою україноцентрічної CAPTCHA верифікації.

## ✨ Особливості

- 🛡️ Автоматична верифікація нових учасників
- 🇺🇦 Україноцентрічні питання (Слава Україні, історія, культура)
- ⏱️ Таймер на відповідь (за замовчуванням 2 хвилини)
- 🔄 Кілька спроб на відповідь (за замовчуванням 3)
- 🚫 Автоматичне видалення при невдачі
- 🔒 Обмеження прав до проходження верифікації
- 🧹 Автоматичне видалення службових повідомлень

## 📋 Вимоги

- Python 3.10+
- Telegram Bot Token (отримайте від [@BotFather](https://t.me/BotFather))

## 🚀 Встановлення

1. **Клонуйте репозиторій або завантажте файли**

2. **Встановіть залежності:**
```bash
pip install -r requirements.txt
```

3. **Створіть файл `.env` на основі `.env.example`:**
```bash
cp .env.example .env
```

4. **Відредагуйте `.env` та додайте ваш Bot Token:**
```env
BOT_TOKEN=your_bot_token_here
```

## 🔧 Налаштування

### Отримання Bot Token

1. Відкрийте [@BotFather](https://t.me/BotFather) в Telegram
2. Відправте команду `/newbot`
3. Введіть назву та username для бота
4. Скопіюйте отриманий токен в `.env`

### Додавання бота до групи

1. Додайте бота до вашої групи
2. Надайте йому права адміністратора з наступними правами:
   - ✅ Delete messages (видалення повідомлень)
   - ✅ Ban users (бан користувачів)
   - ✅ Invite users (інвайт користувачів)

### Налаштування параметрів

У файлі `.env` ви можете налаштувати:

```env
# Час на відповідь (в секундах)
CAPTCHA_TIMEOUT=120

# Кількість спроб
MAX_ATTEMPTS=3

# ID конкретних чатів (опціонально)
ALLOWED_CHAT_IDS=-1001234567890,-1009876543210
```

### Обмеження групами

Якщо `ALLOWED_CHAT_IDS` порожній, бот захищає будь-яку групу, куди його додали адміном. Якщо задано, він працює лише в цих групах, а з інших одразу виходить. Так ніхто не навантажить ваш екземпляр своєю групою.

ID групи можна дізнатись, переславши будь-яке її повідомлення боту [@userinfobot](https://t.me/userinfobot) або з логів цього бота: при вході нового учасника він пише назву й ID чату.

## ▶️ Запуск

```bash
python bot.py
```

Ви побачите повідомлення:
```
Бот запущено! 🇺🇦
```

Тести:

```bash
pip install pytest
python -m pytest tests/
```

## ☁️ Деплой

Бот працює через long polling: він сам забирає оновлення з Telegram, тож публічна адреса й вебхук йому не потрібні. На будь-якій платформі дотримуйтесь трьох правил:

- **Одна копія.** Дві копії з тим самим токеном отримують від Telegram помилку `Conflict` і гублять оновлення. Якщо платформа запускає кілька копій, залиште одну.
- **Без сну.** Бот має працювати постійно. Режими, що зупиняють сервіс без вхідного трафіку, вимикайте: заснулий бот не перевіряє нових учасників.
- **Токен лише в змінних середовища чи секретах платформи**, не в коді й не в образі.

| Змінна | Обов'язкова | Значення |
|---|---|---|
| `BOT_TOKEN` | так | токен від @BotFather |
| `ALLOWED_CHAT_IDS` | ні | ID груп через кому; порожньо = будь-яка група |
| `CAPTCHA_TIMEOUT` | ні | секунд на відповідь, за замовчуванням 120 |
| `MAX_ATTEMPTS` | ні | кількість спроб, за замовчуванням 3 |
| `QUESTIONS_FILE` | ні | шлях до JSON зі своїми питаннями |
| `PORT` | ні | порт перевірки стану `/health`, за замовчуванням 8080 |

### Docker на своєму сервері

Підходить для VPS, віртуальної машини (зокрема Compute Engine) чи домашнього сервера.

```bash
git clone https://github.com/snegireff/antispam-bot.git
cd antispam-bot
cp .env.example .env    # впишіть BOT_TOKEN і, за бажанням, ALLOWED_CHAT_IDS
docker build -t antispam-bot .
docker run -d --name antispam-bot --restart unless-stopped --env-file .env antispam-bot
docker logs -f antispam-bot
```

`--restart unless-stopped` піднімає бота після збою й перезавантаження сервера. Файл `.env` не потрапляє в образ: його читає лише `docker run`. Свої питання підключіть томом: `-v "$PWD/questions.json:/data/questions.json:ro" -e QUESTIONS_FILE=/data/questions.json`.

Оновлення: `git pull`, `docker build -t antispam-bot .`, `docker rm -f antispam-bot` і знову `docker run` з команди вище.

### Linux або Raspberry Pi без Docker (systemd)

```bash
git clone https://github.com/snegireff/antispam-bot.git ~/antispam-bot
cd ~/antispam-bot
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env    # впишіть BOT_TOKEN
chmod 600 .env
```

Створіть `/etc/systemd/system/antispam-bot.service` і замініть `pi` на свого користувача:

```ini
[Unit]
Description=Telegram anti-spam bot
After=network-online.target
Wants=network-online.target

[Service]
User=pi
WorkingDirectory=/home/pi/antispam-bot
ExecStart=/home/pi/antispam-bot/.venv/bin/python bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now antispam-bot
journalctl -u antispam-bot -f
```

### Google Cloud Run

Потрібні проєкт GCP з увімкненою оплатою і [gcloud CLI](https://cloud.google.com/sdk/docs/install).

```bash
gcloud auth login
read -rs BOT_TOKEN && export BOT_TOKEN    # вставте токен і натисніть Enter, на екрані його не видно
PROJECT_ID=your-project ALLOWED_CHAT_IDS=-1001234567890 ./deploy.sh
```

`deploy.sh` вмикає потрібні API, збирає образ і створює сервіс з однією копією, закритий для анонімних запитів. Скрипт вмикає оплату за екземпляр (`--no-cpu-throttling`), бо за замовчуванням Cloud Run [виділяє CPU лише під час обробки запитів](https://cloud.google.com/run/docs/configuring/billing-settings), а бот працює без вхідних запитів. Цей режим дорожчий і вимагає щонайменше 512 MiB пам'яті.

Логи:

```bash
gcloud run services logs read antispam-bot --region europe-west1 --project your-project --limit 50
```

Як тримати токен у Secret Manager замість змінної, описано в [DEPLOY.md](DEPLOY.md).

### Fly.io

Потрібен [flyctl](https://fly.io/docs/flyctl/install/).

```bash
git clone https://github.com/snegireff/antispam-bot.git && cd antispam-bot
fly launch --no-deploy --ha=false --auto-stop=off
fly secrets set BOT_TOKEN=ваш_токен ALLOWED_CHAT_IDS=-1001234567890
fly deploy --ha=false
fly status    # має бути одна запущена машина
fly logs
```

`--ha=false` лишає одну машину замість двох, а `--auto-stop=off` не дає Fly зупиняти бота без вхідного трафіку ([документація](https://fly.io/docs/flyctl/cmd/fly_launch/)). Якщо `fly.toml` у вас уже є, перевірте в ньому `auto_stop_machines = "off"`.

### Railway

1. Зробіть fork цього репозиторію.
2. У Railway: **New Project** → **GitHub repo** → свій fork ([quick start](https://docs.railway.com/quick-start)). `Dockerfile` у корені Railway [знайде сам](https://docs.railway.com/builds/dockerfiles).
3. У вкладці **Variables** сервісу додайте `BOT_TOKEN` і, за бажанням, `ALLOWED_CHAT_IDS`, потім застосуйте зміни.
4. Не вмикайте **Serverless** у налаштуваннях сервісу і не додавайте реплік: потрібна одна копія, що працює постійно.

### Render

Безкоштовний web service на Render [засинає після 15 хвилин без вхідного трафіку](https://render.com/docs/free), і бот у ньому зупиниться. Тому потрібен [Background Worker](https://render.com/docs/background-workers), а безкоштовного тарифу для нього немає.

1. Зробіть fork репозиторію.
2. У Render створіть **Background Worker** зі свого fork і в полі **Language** оберіть **Docker**.
3. У розділі **Environment** додайте `BOT_TOKEN` і, за бажанням, `ALLOWED_CHAT_IDS`.

## 📝 Як працює

1. **Новий користувач приєднується** до групи
2. **Бот обмежує його права** (може лише писати текст)
3. **Відправляє випадкове україноцентрічне питання**
4. **Користувач має 2 хвилини та 3 спроби** відповісти
5. **При правильній відповіді:**
   - Повертаються всі права
   - Відображається привітання
6. **При неправильній відповіді або таймауті:**
   - Користувач видаляється з групи
   - Повідомлення автоматично очищуються

## 🇺🇦 Приклади питань

- Слава Україні! → **Героям слава!**
- Воля або... → **Смерть!**
- Столиця України: → **Київ**
- Крим – це... → **Україна**
- Хто написав "Заповіт"? → **Тарас Шевченко**
- та інші...

## 🛠️ Додавання власних питань

Питання й відповіді з `questions.py` публічні, тож автор спам-бота може навчити його відповідати. Для своєї групи краще тримати питання в окремому JSON-файлі поза репозиторієм і вказати шлях у змінній `QUESTIONS_FILE`. Формат такий самий, як у прикладі нижче, лише списком `[...]`.

Або відредагуйте файл `questions.py`:

```python
{
    "question": "Ваше питання?",
    "answers": ["відповідь1", "відповідь2", "альтернатива"],
    "correct_display": "Правильна відповідь"
}
```

## 📊 Структура проєкту

```
antispam_bot/
├── bot.py              # Головний файл бота
├── config.py           # Конфігурація
├── questions.py        # База питань
├── requirements.txt    # Залежності
├── deploy.sh           # Деплой на Cloud Run
├── tests/              # Тести
├── .env.example        # Приклад конфігурації
├── .gitignore         # Git ignore файл
└── README.md          # Ця інструкція
```

## 🐛 Troubleshooting

### Бот не реагує на нових користувачів

1. Перевірте, чи бот є адміністратором групи
2. Переконайтесь, що бот має права на видалення повідомлень та бан користувачів

### Помилка "Unauthorized"

Перевірте правильність `BOT_TOKEN` у файлі `.env`

### Бот не видаляє повідомлення

Надайте боту права адміністратора з правом видаляти повідомлення

## 📄 Ліцензія

[MIT](LICENSE). Слава Україні! 🇺🇦

## 🤝 Внесок

Вітаються pull requests з новими україноцентрічними питаннями або покращеннями функціоналу!

## 💬 Підтримка

Якщо виникли питання або проблеми, створіть issue в репозиторії.

---

**Зроблено з 💙💛 для українських спільнот**
