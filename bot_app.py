import telebot
from telebot import types
import json
import os
import collections
from dotenv import load_dotenv

# Загружаем переменные окружения из файла .env
load_dotenv()

# Получаем токен из .env
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    print("ВНИМАНИЕ: Не найден токен бота! Убедитесь, что вы создали файл .env и добавили туда BOT_TOKEN=ваш_токен")
    exit()

bot = telebot.TeleBot(TOKEN)

# === НАСТРОЙКА ВОПРОСОВ ===
QUESTIONS = [
    {
        "id": "name",
        "question": "Как вас зовут?",
        "type": "text"
    },
    {
        "id": "age",
        "question": "Сколько вам лет?",
        "type": "text"
    },
    {
        "id": "language",
        "question": "Ваш любимый язык программирования?",
        "type": "choice",
        "options": ["Python", "JavaScript", "C++", "Java", "Никакой"]
    },
    {
        "id": "experience",
        "question": "Ваш опыт программирования?",
        "type": "choice",
        "options": ["Меньше года", "1-3 года", "Больше 3 лет", "Не программирую"]
    }
]

# Словарь для хранения ответов и состояния пользователей
# Формат: { chat_id: {"step": 0, "answers": {}} }
user_states = {}

@bot.message_handler(commands=['start', 'help'])
def start_survey(message):
    chat_id = message.chat.id
    # Сбрасываем или инициализируем состояние пользователя
    user_states[chat_id] = {"step": 0, "answers": {}}
    
    bot.send_message(chat_id, "Здравствуйте! Пожалуйста, заполните анкету.\nЧтобы прервать анкету, отправьте /cancel.\nПосмотреть статистику: /stats")
    ask_question(message)

@bot.message_handler(commands=['stats'])
def show_stats(message):
    chat_id = message.chat.id
    filename = "answers.json"
    
    if not os.path.exists(filename):
        bot.send_message(chat_id, "Пока нет ни одной сохраненной анкеты для статистики.")
        return
        
    try:
        with open(filename, "r", encoding="utf-8") as f:
            all_data = json.load(f)
    except json.JSONDecodeError:
        bot.send_message(chat_id, "Ошибка чтения файла с ответами.")
        return
        
    if not all_data:
        bot.send_message(chat_id, "Пока нет ни одной сохраненной анкеты для статистики.")
        return

    # Подсчет статистики
    valid_ages = []
    languages = []
    experiences = []
    
    for entry in all_data:
        age_str = str(entry.get("age", ""))
        if age_str.isdigit():
            valid_ages.append(int(age_str))
            
        lang = entry.get("language")
        if lang:
            languages.append(lang)
            
        exp = entry.get("experience")
        if exp:
            experiences.append(exp)
            
    # Средний возраст
    if valid_ages:
        avg_age = sum(valid_ages) / len(valid_ages)
        avg_age_text = f"{avg_age:.1f} лет"
    else:
        avg_age_text = "Нет данных"
        
    # Самый популярный язык
    if languages:
        most_common_lang = collections.Counter(languages).most_common(1)[0][0]
    else:
        most_common_lang = "Нет данных"
        
    # Средний / самый частый опыт
    if experiences:
        most_common_exp = collections.Counter(experiences).most_common(1)[0][0]
    else:
        most_common_exp = "Нет данных"
        
    stats_msg = (
        "📊 <b>Статистика по анкетам:</b>\n\n"
        f"👥 Всего анкет: {len(all_data)}\n"
        f"🎂 Средний возраст: {avg_age_text}\n"
        f"💻 Самый популярный язык: {most_common_lang}\n"
        f"⏳ Средний (самый частый) опыт: {most_common_exp}"
    )
    
    markup = types.InlineKeyboardMarkup()
    btn = types.InlineKeyboardButton("📋 Заполнить анкету", callback_data="start_survey")
    markup.add(btn)
    
    bot.send_message(chat_id, stats_msg, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == "start_survey")
def callback_start_survey(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    # Сбрасываем счетчик вопросов
    user_states[chat_id] = {"step": 0, "answers": {}}
    
    # Сразу задаем первый вопрос без приветствия
    ask_question(call.message)

@bot.message_handler(commands=['cancel'])
def cancel_survey(message):
    chat_id = message.chat.id
    if chat_id in user_states:
        del user_states[chat_id]
        bot.send_message(chat_id, "Анкетирование прервано.", reply_markup=types.ReplyKeyboardRemove())
    else:
        bot.send_message(chat_id, "Вы не начинали анкету. Напишите /start для начала.")

def ask_question(message):
    chat_id = message.chat.id
    state = user_states.get(chat_id)
    if not state:
        return
    
    step = state["step"]
    
    if step < len(QUESTIONS):
        q = QUESTIONS[step]
        
        if q["type"] == "text":
            # Вопрос с текстовым ответом: убираем клавиатуру (если она была)
            markup = types.ReplyKeyboardRemove()
            bot.send_message(chat_id, q["question"], reply_markup=markup)
            bot.register_next_step_handler(message, process_text_answer)
            
        elif q["type"] == "choice":
            # Вопрос с вариантами: создаем клавиатуру с кнопками
            markup = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
            for option in q["options"]:
                markup.add(types.KeyboardButton(option))
            
            msg = bot.send_message(chat_id, q["question"], reply_markup=markup)
            bot.register_next_step_handler(msg, process_choice_answer)
    else:
        # Все вопросы пройдены
        save_answers(state["answers"], chat_id)
        del user_states[chat_id] # Очищаем состояние

def process_text_answer(message):
    if message.text and message.text.startswith('/'):
        # Вручную передаем команду в нужный обработчик, так как step_handler перехватывает её
        if message.text == '/start':
            start_survey(message)
        elif message.text == '/cancel':
            cancel_survey(message)
        elif message.text == '/stats':
            show_stats(message)
        return

    chat_id = message.chat.id
    state = user_states.get(chat_id)
    if not state:
        return

    step = state["step"]
    q = QUESTIONS[step]
    text = message.text.strip()

    # Валидация аналогично GUI версии
    if q["id"] == "name":
        clean_name = text.replace(" ", "").replace("-", "")
        if not clean_name.isalpha():
            msg = bot.send_message(chat_id, "Ошибка ввода: Имя должно состоять только из букв (допускаются пробелы и дефисы)!\nПопробуйте еще раз:")
            bot.register_next_step_handler(msg, process_text_answer)
            return
        if len(text) < 2:
            msg = bot.send_message(chat_id, "Ошибка ввода: Имя слишком короткое!\nПопробуйте еще раз:")
            bot.register_next_step_handler(msg, process_text_answer)
            return
            
    elif q["id"] == "age":
        if not text.isdigit():
            msg = bot.send_message(chat_id, "Ошибка ввода: Возраст должен быть целым числом!\nПопробуйте еще раз:")
            bot.register_next_step_handler(msg, process_text_answer)
            return
        if not (1 <= int(text) <= 150):
            msg = bot.send_message(chat_id, "Ошибка ввода: Пожалуйста, укажите реальный возраст (от 1 до 150 лет)!\nПопробуйте еще раз:")
            bot.register_next_step_handler(msg, process_text_answer)
            return

    # Сохраняем ответ и переходим к следующему шагу
    state["answers"][q["id"]] = text
    state["step"] += 1
    ask_question(message)

def process_choice_answer(message):
    if message.text and message.text.startswith('/'):
        if message.text == '/start':
            start_survey(message)
        elif message.text == '/cancel':
            cancel_survey(message)
        elif message.text == '/stats':
            show_stats(message)
        return

    chat_id = message.chat.id
    state = user_states.get(chat_id)
    if not state:
        return

    step = state["step"]
    q = QUESTIONS[step]
    text = message.text.strip()
    
    # Валидация: выбран ли предложенный вариант
    if text not in q["options"]:
        msg = bot.send_message(chat_id, "Пожалуйста, выберите вариант, используя кнопки на клавиатуре.")
        bot.register_next_step_handler(msg, process_choice_answer)
        return

    state["answers"][q["id"]] = text
    state["step"] += 1
    ask_question(message)

def save_answers(result, chat_id):
    filename = "answers.json"
    
    # Читаем старые ответы, если есть (как в gui_app.py)
    all_data = []
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                all_data = json.load(f)
        except json.JSONDecodeError:
            all_data = []

    # Добавляем новую анкету
    all_data.append(result)

    # Сохраняем обратно в файл
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=4)

    # Уведомляем пользователя
    bot.send_message(chat_id, "Успех! Ваши ответы сохранены в базу данных.\nСпасибо за участие!", reply_markup=types.ReplyKeyboardRemove())

if __name__ == "__main__":
    print("Бот успешно запущен... Ожидание сообщений.")
    # infinity_polling с параметром none_stop позволяет боту работать непрерывно и игнорировать ошибки сети
    bot.infinity_polling(none_stop=True)
