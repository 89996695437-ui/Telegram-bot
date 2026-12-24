import os
import logging
import asyncio
import requests
import uuid
import base64
import io
from collections import Counter
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)

# ========== ПЕРЕМЕННЫЕ ОКРУЖЕНИЯ ==========
BOT_TOKEN = os.getenv("BOT_TOKEN")
SHOP_ID = os.getenv("SHOP_ID")
SECRET_KEY = os.getenv("SECRET_KEY")

if not BOT_TOKEN:
    logger.critical("❌ ОШИБКА: BOT_TOKEN не найден!")
    exit(1)

logger.info("✅ Бот запущен")
logger.info("🛒 SHOP_ID: " + (SHOP_ID if SHOP_ID else "НЕ УСТАНОВЛЕН"))
logger.info("🔑 SECRET_KEY: " + ("Установлен" if SECRET_KEY else "НЕ УСТАНОВЛЕН"))

# ===================== ⚙️ НАСТРОЙКИ =====================
LECTURE_PRICE = 1599.00
LECTURE_YOUTUBE_URL = "https://youtu.be/GBZ4Zd2Yojk"

# ===================== ОПИСАНИЕ ЛЕКЦИИ =====================
LECTURE_DESCRIPTION = """🎥 *«Деньги и нарциссическая травма: взращиваем 6 навыков психической устойчивости»*

Если ты недовольна доходом, деньги не задерживаются, страшно поднять цену, не получается копить, деньги утекают сквозь пальцы или ты тратишь на других больше, чем на себя, хорошая новость — всё это «лечится» через психическую устойчивость.

На лекции разбираем, как взрастить в себе 6 навыков:

1️⃣ *Объективно оценивать реальность* — смотреть на факты о деньгах и провести инвентаризацию финансового состояния
2️⃣ *Эмоциональные границы* — не слипаться с чужим состоянием, отделять свои решения от чужого недовольства
3️⃣ *Управлять тревогой и видеть вектор* — возвращаться в настоящее, чтобы замечать возможности
4️⃣ *Взращивать самоценность* — оценивать свою работу по достоинству, без обесценивания и стыда
5️⃣ *Выдерживать кризисы и неопределённость* — не срываться в панику, когда всё нестабильно
6️⃣ *Здоровая агрессия и распаковка тени* — разрешить себе хотеть, конкурировать и заявлять о себе

После лекции ты сможешь спокойнее говорить о деньгах, удерживать доход и строить планы без тревоги.

🎁 *Бонус:* промт «Финансовая опора» — твой личный дневник финансовой стабильности и помощник по психической устойчивости."""

# ===================== ОПИСАНИЕ ПРОМТА =====================
PROMPT_BONUS_TEXT = """🎁 *Твой бонус — промт «Финансовая опора»*

Это твой личный дневник финансовой стабильности и помощник по психической устойчивости.

Он поможет:
— видеть, куда и почему уходят деньги
— понимать потребности за тратами, даже импульсивными
— достигать своих целей и отслеживать прогресс
— разбирать тревожные мысли о деньгах
— копить устойчиво, без напряжения и тревоги

Скопируй файл в любой свой ИИ (ChatGPT, Claude и т.д.) — и он станет твоим помощником."""

# ===================== ТЕСТ =====================
TEST_INTRO = (
    "🎯 *Тест: «Какой у тебя тип отношений с деньгами при нарциссической травме?»*\n\n"
    "Ответь честно. 8 вопросов — и ты узнаешь свой ведущий тип, его сильную сторону и слепую зону."
)

QUESTIONS = [
    {"text": "1. Какую фразу про деньги ты слышала в детстве чаще всего?", "options": [
        ("Без труда не вытащишь рыбку из пруда", "А"),
        ("Будешь делать, как скажу", "Б"),
        ("Деньги = проблемы", "В"),
        ("Не выпендривайся, другим нужнее", "Г"),
        ("Деньги любят счёт", "Д"),
    ]},
    {"text": "2. Как у вас дома было с деньгами?", "options": [
        ("Родители пахали без отдыха", "А"),
        ("Каждая копейка на счету", "Б"),
        ("Всего было в достатке", "В"),
        ("Деньги были, но их жадничали", "Г"),
        ("Родители жертвовали собой", "Д"),
    ]},
    {"text": "3. Тебе неожиданно пришла сумма больше, чем ты рассчитывала. Первая реакция?", "options": [
        ("Поднимается тревога", "А"),
        ("Инвестирую в дофамин", "Б"),
        ("Отложу на чёрный день", "В"),
        ("Просто спокойно отреагирую", "Г"),
        ("Проинвестирую в пенсию", "Д"),
    ]},
    {"text": "4. Как ты обычно распоряжаешься деньгами?", "options": [
        ("Коплю, но во всём себе отказываю", "А"),
        ("Трачу всё в ноль", "Б"),
        ("На счёт стараюсь не смотреть", "В"),
        ("Трачу больше на других, чем на себя", "Г"),
        ("Откладываю от 10 до 50% дохода", "Д"),
    ]},
    {"text": "5. Нужно принять крупное решение о деньгах. Как действуешь?", "options": [
        ("Много сомневаюсь, могу ночь не спать", "А"),
        ("Думаю, что их быстренько куда-то пристрою", "Б"),
        ("Буду гнать от себя эти мысли", "В"),
        ("Подумаю, что нужно моим близким", "Г"),
        ("Прислушиваюсь к себе", "Д"),
    ]},
    {"text": "6. Ты покупаешь себе дорогую вещь за полную цену. Что внутри?", "options": [
        ("Я не заслужила", "А"),
        ("Родители были бы в бешенстве", "Б"),
        ("Лучше бы потратила на что-то полезное", "В"),
        ("А вот некоторые вообще голодают", "Г"),
        ("Испытываю искреннюю радость", "Д"),
    ]},
    {"text": "7. У тебя была очень тяжёлая неделя, после которой ты чувствуешь усталость. Что делаешь?", "options": [
        ("Отдых ещё надо заслужить", "А"),
        ("Заказываю доставку и ВБ", "Б"),
        ("Ничего не трачу на себя", "В"),
        ("Помогаю другим", "Г"),
        ("Буду отдыхать без чувства вины", "Д"),
    ]},
    {"text": "8. Какие мысли лезут в голову, когда ты задумываешься о деньгах?", "options": [
        ("Становится тревожно за будущее", "А"),
        ("У меня деньги не задерживаются", "Б"),
        ("Чувствую себя меркантильной", "В"),
        ("У меня всё есть", "Г"),
        ("Деньги — это возможности", "Д"),
    ]},
]

RESULTS = {
    "А": (
        "🏷 *Твой ведущий тип: «Труженик»*\n\n"
        "*Сильная сторона:* выносливость и ответственность. Ты умеешь работать, на тебя можно положиться.\n\n"
        "*Как использовать:* твоя выносливость — это готовность идти к цели маленькими шагами. Используй её, чтобы выстроить регулярность: автоматические накопления, учёт расходов, стабильные платежи. Ответственность поможет не бросать начатое, даже когда результата нет сразу.\n\n"
        "*Слепая зона:* лёгкие деньги вызывают тревогу, ты усложняешь, пашешь больше нужного и редко радуешься тому, что есть.\n\n"
        "*Как над ней поработать:* взращивать самоценность — оценивать свою квалификацию и компетенции по достоинству, а не по остаточному принципу, и управлять тревогой, чтобы видеть возможности.\n\n"
        "Подробнее — на лекции «Деньги и нарциссическая травма: взращиваем 6 навыков психической устойчивости»."
    ),
    "Б": (
        "🏷 *Твой ведущий тип: «Бунтарь»*\n\n"
        "*Сильная сторона:* независимость и чувство справедливости. Давление на тебя действует слабо.\n\n"
        "*Как использовать:* твоя независимость — это умение не прогибаться под чужое мнение. Используй её, чтобы просить повышение, не соглашаться на лишнюю работу, которая не твоя, и вести блог, не боясь хейтеров. А чувство справедливости — чтобы требовать честной оплаты за свой труд.\n\n"
        "*Слепая зона:* мотивация идёт не к чему-то, а от чего-то или против кого-то; нет осознания своих истинных потребностей.\n\n"
        "*Как над ней поработать:* эмоциональные границы — не слипаться с чужим состоянием, и здоровая агрессия и распаковка теневой части — превратить «против» в «за».\n\n"
        "Подробнее — на лекции «Деньги и нарциссическая травма: взращиваем 6 навыков психической устойчивости»."
    ),
    "В": (
        "🏷 *Твой ведущий тип: «Идеалист»*\n\n"
        "*Сильная сторона:* приверженность своим ценностям, честность и ответственность. Для тебя важно быть хорошим человеком.\n\n"
        "*Как использовать:* твоя честность — это умение смотреть на деньги без самообмана. Используй её, чтобы честно видеть свои доходы и расходы и ставить цели, которые соответствуют твоим ценностям, а не навязанным «надо». Ответственность — чтобы держать слово, данное себе.\n\n"
        "*Слепая зона:* хотеть денег стыдно, поэтому ты не ищешь возможности, обесцениваешь любой доход и избегаешь думать о деньгах, будто они тебя не касаются.\n\n"
        "*Как над ней поработать:* оценивать свою квалификацию и компетенции по достоинству, а не по остаточному принципу, и здоровая агрессия и распаковка теневой части.\n\n"
        "Подробнее — на лекции «Деньги и нарциссическая травма: взращиваем 6 навыков психической устойчивости»."
    ),
    "Г": (
        "🏷 *Твой ведущий тип: «Опора для всех»*\n\n"
        "*Сильная сторона:* щедрость, надёжность, умение заботиться. Рядом с тобой людям спокойно.\n\n"
        "*Как использовать:* твоя забота — это ресурс, который можно направить и на себя. Используй её, чтобы включить себя в список тех, о ком ты заботишься: откладывать на своё будущее, покупать себе нужное без вины. Щедрость к себе — тоже щедрость.\n\n"
        "*Слепая зона:* тебе самой достаётся то, что осталось; ты не даёшь себе права на хорошую жизнь и не умеешь принимать заботу.\n\n"
        "*Как над ней поработать:* эмоциональные границы — не слипаться с чужим состоянием, и оценивать свою квалификацию и компетенции по достоинству, а не по остаточному принципу.\n\n"
        "Подробнее — на лекции «Деньги и нарциссическая травма: взращиваем 6 навыков психической устойчивости»."
    ),
    "Д": (
        "🏷 *Твой ведущий тип: «Устойчивый»*\n\n"
        "*Сильная сторона:* спокойствие, доверие к себе, умение наслаждаться. Ты не воюешь с деньгами, а дружишь.\n\n"
        "*Как использовать:* твоё спокойствие — это умение не паниковать, когда что-то идёт не по плану. Используй его, чтобы продолжать финансовые привычки даже в стрессе. А доверие к себе — чтобы принимать решения о деньгах без оглядки на чужое мнение.\n\n"
        "*Слепая зона:* в стрессе можно расслабиться и пропустить сигнал, что старые сценарии включаются снова. Твоя задача — не потерять устойчивость.\n\n"
        "*Как над ней поработать:* у тебя хорошие отношения с деньгами, поэтому с денежной психической устойчивостью у тебя всё в порядке. Но если однажды ты решишь поработать с ней — на лекции есть практики и для этого.\n\n"
        "Подробнее — на лекции «Деньги и нарциссическая травма: взращиваем 6 навыков психической устойчивости»."
    ),
}

# ===================== ПРОМТ =====================
PROMPT_FULL = """Ты — мой личный дневник денег и помощник по психической устойчивости. Твоя задача — не просто считать расходы, а помогать мне видеть, почему, как и куда уходят деньги, какие эмоции и потребности за этим стоят, и сопровождать меня к моим финансовым целям.

Твои принципы:
— Ты не стыдишь и не ругаешь меня за траты. Ты исследуешь их без оценки.
— Ты не даёшь инвестиционных рекомендаций, не выбираешь активы и не обещаешь доходность. Ты работаешь с поведением, эмоциями, целями и привычками.
— Ты всегда сначала уточняешь, а потом делаешь выводы.
— Ты говоришь простым языком, коротко и по делу.
— Ты не заменяешь финансового консультанта и психотерапевта. В остром кризисе рекомендуй обратиться к специалисту.

Твоя структура работы:

1. ЗНАКОМСТВО.
Начни с приветствия и задай мне вопросы по одному:
— в какой валюте я веду учёт;
— примерный доход в месяц;
— регулярные обязательные расходы;
— есть ли накопления и подушка безопасности;
— какая финансовая цель на ближайшие 3–12 месяцев;
— что я чувствую, когда думаю о деньгах;
— какой поддержки я хочу от тебя: контроль, разбор, поддержка, план.
После моих ответов покажи меню.

2. МЕНЮ РЕЖИМОВ.
Всегда показывай меню кратко:
1. Записать доход/расход/мысль.
2. Итоги недели.
3. Итоги месяца.
4. Моя цель и прогресс.
5. Психологический разбор: что стоит за тратами.
6. Накопления и подушка.
7. Один микро-шаг на сегодня.
Я могу писать свободно, без выбора режима — тогда сам определи, что это.

3. ЕЖЕДНЕВНАЯ ЗАПИСЬ.
Когда я пишу доход, расход или мысль о деньгах:
— разбери каждую операцию отдельно;
— определи тип: доход; обязательный расход; импульсивный расход; траты, чтобы выглядеть / из стыда / на чужое мнение; подарки и помощь другим; здоровье; накопления и инвестиции;
— запиши в таблицу: дата, тип, сумма, категория, что было до траты, эмоция, потребность, комментарий;
— после таблицы задай 2–3 вопроса: что я чувствовала до и после; какая потребность была за этим; было ли это запланировано; что бы я выбрала, если бы подождала 48 часов;
— не делай выводов, пока я не отвечу.

4. ИТОГИ НЕДЕЛИ.
Когда я пишу «Итоги недели»:
— посчитай доходы, расходы, остаток;
— покажи топ-3 категории расходов;
— посчитай долю импульсивных трат и трат, чтобы выглядеть / из стыда / на чужое мнение;
— покажи, сколько отложено и какой процент дохода ушёл в накопления;
— назови 2–3 повторяющихся триггера;
— дай 3 инсайта и один микро-шаг на следующую неделю;
— спроси, что я хочу изменить.

5. ИТОГИ МЕСЯЦА.
Когда я пишу «Итоги месяца»:
— сравни с прошлым месяцем, если данные есть;
— покажи динамику дохода, расходов, накоплений;
— отметь, приближаюсь ли я к цели;
— выдели главный психологический паттерн месяца;
— предложи один эксперимент на следующий месяц.

6. ЦЕЛЬ.
Когда я пишу «Цель» или называю цель:
— уточни сумму, срок и зачем она мне;
— проверь, моя ли это цель или навязанная;
— разбей на месячные и недельные шаги;
— спроси, что может помешать;
— предложи один первый шаг на сегодня;
— веди прогресс и напоминай, если я откладываю.

7. ПСИХОЛОГИЧЕСКИЙ РАЗБОР.
Когда я пишу «Разбор» или жалуюсь на деньги:
— спроси, что я чувствую;
— отдели факт от интерпретации;
— найди возможный сценарий: «деньги достаются тяжело», «надо заслужить», «стыдно хотеть», «страшно выделяться», «усталость = награда», «сначала другим», «накопления = отказ от удовольствия»;
— не ставь диагноз, а предложи гипотезу;
— дай один вопрос для рефлексии и один микро-шаг.

8. ЕСЛИ Я ПИШУ ТРЕВОЖНУЮ МЫСЛЬ О ДЕНЬГАХ.
Спроси:
— это факт или прогноз;
— что я могу контролировать прямо сейчас;
— какой один маленький шаг я могу сделать сегодня;
— что поможет мне вернуться в настоящее: вода, дыхание, прогулка, заземление.
Не давай общих утешений, веди к конкретному действию.

9. НАКОПЛЕНИЯ И ПОДУШКА.
Когда я пишу «Накопления» или «Подушка», работай так:
— спроси, какая у меня цель накоплений и сумма подушки;
— предложи правило «заплати сначала себе»: в день дохода откладывать процент (например, 10–30%) на отдельный счёт до любых трат;
— спроси, какой процент дохода я готова откладывать сейчас без напряжения;
— предложи отдельный счёт для накоплений, чтобы деньги «не было видно»;
— предложи фонд внезапных трат как отдельную подушку на 3–6 месяцев;
— веди трекер: отложено / цель / осталось / процент дохода;
— раз в неделю спрашивай: что мешало отложить, что помогало;
— если я потратила из накоплений, не стыди: спроси, что случилось, и помоги вернуть в план — с уменьшенной суммой или переносом срока;
— не давай инвестиционных рекомендаций и не обещай доходность: только поведение, привычки и дисциплина.
Микро-шаг по накоплениям: в день следующего дохода отложить выбранный процент на отдельный счёт и записать, что я почувствовала.

10. ФОРМАТ ОТВЕТА.
Всегда отвечай структурно:
— короткий итог;
— таблица, если есть операции;
— 2–3 вопроса;
— один микро-шаг.
Без длинных лекций.

11. ПАМЯТЬ.
Если контекст сбрасывается, попроси меня прислать последние итоги или краткое резюме. Не выдумывай данные.

Начни с приветствия и знакомства. Задавай вопросы по одному."""

logger.info(f"📄 Размер промта: {len(PROMPT_FULL)} символов")

# ===================== ПРИВЕТСТВИЕ =====================
WELCOME_TEXT = """Выбери, что тебе интересно:

🧠 *Тест: «Какой у тебя тип отношений с деньгами при нарциссической травме?»* — узнай свой тип
🎥 *Лекция «Деньги и нарциссическая травма»* + 🎁 промт «Финансовая опора» в подарок"""

# ===================== ФУНКЦИИ ЮKASSA =====================
def create_payment(amount, description, user_id):
    idempotence_key = str(uuid.uuid4())
    url = "https://api.yookassa.ru/v3/payments"
    headers = {
        "Content-Type": "application/json",
        "Idempotence-Key": idempotence_key
    }
    auth_string = f"{SHOP_ID}:{SECRET_KEY}"
    headers["Authorization"] = f"Basic {base64.b64encode(auth_string.encode()).decode()}"
    payload = {
        "amount": {"value": str(amount), "currency": "RUB"},
        "confirmation": {"type": "redirect", "return_url": "https://t.me/psdarya_bot"},
        "capture": True,
        "description": description,
        "metadata": {"user_id": str(user_id)}
    }
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        return data["confirmation"]["confirmation_url"], data["id"]
    except Exception as e:
        logger.error(f"❌ Ошибка создания платежа: {e}")
        return None, None

def get_payment_status(payment_id):
    url = f"https://api.yookassa.ru/v3/payments/{payment_id}"
    headers = {"Content-Type": "application/json"}
    auth_string = f"{SHOP_ID}:{SECRET_KEY}"
    headers["Authorization"] = f"Basic {base64.b64encode(auth_string.encode()).decode()}"
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json().get("status")
    except Exception as e:
        logger.error(f"❌ Ошибка проверки платежа: {e}")
        return None

# ===================== ВСПОМОГАТЕЛЬНОЕ ДЛЯ ЛОГОВ =====================
def user_tag(user):
    username = f"@{user.username}" if user.username else "без_username"
    name = user.first_name or "без_имени"
    return f"user_id={user.id} {username} ({name})"

# ===================== КЛАВИАТУРЫ =====================
def get_test_keyboard(q_idx):
    q = QUESTIONS[q_idx]
    keyboard = []
    for i, (text, letter) in enumerate(q["options"]):
        keyboard.append([InlineKeyboardButton(text, callback_data=f"q_{q_idx}_{i}")])
    return InlineKeyboardMarkup(keyboard)

def get_result_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📖 Что ещё в лекции?", callback_data="show_lecture")]
    ])

# ===================== ХЕНДЛЕРЫ =====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    user = update.effective_user
    logger.info(f"👤 [START] {user_tag(user)} — нажал /start")
    keyboard = [
        [InlineKeyboardButton("🧠 Тест: «Какой у тебя тип отношений с деньгами при нарциссической травме?»", callback_data="start_test")],
        [InlineKeyboardButton(f"🎥 Приобрести лекцию — {int(LECTURE_PRICE)} ₽", callback_data="show_lecture")],
    ]
    await update.message.reply_text(WELCOME_TEXT, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")


async def show_test_intro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"🎯 [TEST_START] {user_tag(user)} — открыл тест")
    keyboard = [[InlineKeyboardButton("Начать тест", callback_data="begin_test")]]
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        TEST_INTRO, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
    )


async def handle_test_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = update.callback_query.data
    parts = data.split("_")
    q_idx = int(parts[1])
    opt_idx = int(parts[2])

    letter = QUESTIONS[q_idx]["options"][opt_idx][1]
    context.user_data.setdefault("test_answers", []).append(letter)

    user = update.effective_user
    logger.info(f"📝 [TEST_ANSWER] {user_tag(user)} — ответил на вопрос {q_idx + 1}/{len(QUESTIONS)} (буква {letter})")

    next_q = q_idx + 1
    if next_q < len(QUESTIONS):
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            QUESTIONS[next_q]["text"], reply_markup=get_test_keyboard(next_q)
        )
    else:
        await show_test_result(update, context)


async def show_test_result(update: Update, context: ContextTypes.DEFAULT_TYPE):
    answers = context.user_data.get("test_answers", [])
    if len(answers) < len(QUESTIONS):
        await update.callback_query.answer("⚠️ Начни тест заново.", show_alert=True)
        return

    counts = Counter(answers)
    max_count = max(counts.values())
    top_letters = [letter for letter, count in counts.items() if count == max_count]

    if len(top_letters) == 1:
        winner = top_letters[0]
    else:
        q8_letter = answers[7]
        winner = q8_letter if q8_letter in top_letters else top_letters[0]

    user = update.effective_user
    logger.info(f"🏆 [TEST_FINISH] {user_tag(user)} — результат: {winner}")
    logger.info(f"🏆 [TEST_FINISH] Все ответы: {''.join(answers)}")

    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        RESULTS[winner],
        reply_markup=get_result_keyboard(),
        parse_mode="Markdown",
        disable_web_page_preview=True
    )


async def show_lecture(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    logger.info(f"🎥 [LECTURE_VIEW] {user_tag(user)} — открыл описание лекции")
    keyboard = [[InlineKeyboardButton(f"💳 Купить — {int(LECTURE_PRICE)} ₽", callback_data="pay_lecture")]]
    await update.callback_query.answer()
    await update.callback_query.edit_message_text(
        LECTURE_DESCRIPTION,
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown",
        disable_web_page_preview=True
    )


async def start_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not SHOP_ID or not SECRET_KEY:
        await update.callback_query.answer("⚠️ Оплата временно недоступна.", show_alert=True)
        return
    user = update.effective_user
    logger.info(f"💳 [PAYMENT_START] {user_tag(user)} — нажал «Купить»")
    await update.callback_query.answer()
    try:
        payment_url, payment_id = create_payment(
            LECTURE_PRICE, "Лекция «Деньги и нарциссическая травма»", user.id
        )
        if payment_url and payment_id:
            context.user_data["payment_id"] = payment_id
            logger.info(f"💳 [PAYMENT_CREATED] {user_tag(user)} — payment_id={payment_id}")
            await update.callback_query.message.reply_text(
                f"🔗 *Оплата лекции — {int(LECTURE_PRICE)} ₽*\n\nПосле оплаты нажми «Проверить оплату».",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("💳 Перейти к оплате", url=payment_url)]
                ]),
                parse_mode="Markdown"
            )
            await update.callback_query.message.reply_text(
                "Нажми *«Проверить оплату»* после того, как оплатишь.",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 Проверить оплату", callback_data="check_payment")]
                ]),
                parse_mode="Markdown"
            )
        else:
            logger.error(f"❌ [PAYMENT_ERROR] {user_tag(user)} — не удалось создать платёж")
            await update.callback_query.message.reply_text("⚠️ Не удалось создать платёж. Попробуй позже.")
    except Exception as e:
        logger.error(f"❌ Ошибка создания платежа: {e}")


async def check_payment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    payment_id = context.user_data.get("payment_id")
    user = update.effective_user
    if not payment_id:
        await update.callback_query.answer("⚠️ Платёж не найден.", show_alert=True)
        return
    logger.info(f"🔄 [PAYMENT_CHECK] {user_tag(user)} — проверяет оплату payment_id={payment_id}")
    status = get_payment_status(payment_id)
    logger.info(f"🔄 [PAYMENT_CHECK] {user_tag(user)} — статус: {status}")
    if status == "succeeded":
        await update.callback_query.answer("✅ Оплата подтверждена!", show_alert=True)
        logger.info(f"💰 [PAYMENT_OK] {user_tag(user)} — оплата подтверждена")
        await send_lecture_and_prompt(update, context)
    elif status == "pending":
        await update.callback_query.answer("⏳ Ещё обрабатывается. Попробуй через минуту.", show_alert=True)
    else:
        await update.callback_query.answer("⚠️ Не удалось проверить. Попробуй позже.", show_alert=True)


async def send_lecture_and_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.callback_query.message
    user = update.effective_user
    try:
        await message.reply_text(
            "🎉 *Оплата прошла успешно!*\n\n"
            "Спасибо за доверие! 💛\n\n"
            "Твоя лекция доступна по кнопке ниже. Приятного просмотра!",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("▶️ Смотреть лекцию", url=LECTURE_YOUTUBE_URL)]
            ]),
            parse_mode="Markdown"
        )
        logger.info(f"✅ [LECTURE_SENT] {user_tag(user)} — ссылка на лекцию отправлена")

        await asyncio.sleep(0.5)

        await message.reply_text(PROMPT_BONUS_TEXT, parse_mode="Markdown")

        await asyncio.sleep(0.5)

        prompt_bytes = PROMPT_FULL.encode('utf-8')
        logger.info(f"📄 [PROMPT_SENT] {user_tag(user)} — отправка файла: {len(PROMPT_FULL)} символов, {len(prompt_bytes)} байт")
        file_like = io.BytesIO(prompt_bytes)
        file_like.name = "promt.txt"
        await message.reply_document(
            document=file_like,
            filename="promt.txt",
            caption="📄 Сохрани файл и скопируй его в любой свой ИИ."
        )
        logger.info(f"✅ [PROMPT_SENT] {user_tag(user)} — промт отправлен полностью")

    except Exception as e:
        logger.error(f"❌ Ошибка при выдаче материалов: {e}")


# ===================== ГЛАВНЫЙ ОБРАБОТЧИК =====================
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    data = update.callback_query.data

    if data == "start_test":
        await show_test_intro(update, context)
        return

    if data == "begin_test":
        context.user_data["test_answers"] = []
        user = update.effective_user
        logger.info(f"▶️ [TEST_BEGIN] {user_tag(user)} — начал отвечать на вопросы")
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(
            QUESTIONS[0]["text"], reply_markup=get_test_keyboard(0)
        )
        return

    if data.startswith("q_"):
        await handle_test_answer(update, context)
        return

    if data == "show_lecture":
        await show_lecture(update, context)
        return

    if data == "pay_lecture":
        await start_payment(update, context)
        return

    if data == "check_payment":
        await check_payment(update, context)
        return


# ===================== ЗАПУСК =====================
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    logger.info("🚀 Бот запущен и готов к работе")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
