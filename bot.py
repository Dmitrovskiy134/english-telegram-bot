import random
import psycopg2
from psycopg2.extras import RealDictCursor
from telebot import TeleBot, types

# Настройки
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
DB_CONFIG = {
    'host': 'localhost',
    'database': 'english_bot',
    'user': 'postgres',
    'password': "YOUR_BOT_TOKEN_HERE",
    'port': '5432'
}

bot = TeleBot(BOT_TOKEN)


class Command:
    ADD_WORD = 'Добавить слово ➕'
    DELETE_WORD = 'Удалить слово 🔙'
    NEXT = 'Дальше ⏭'
    MY_WORDS = 'Мои слова 📚'


def get_db_connection():
    """Создание подключения к базе данных"""
    try:
        return psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"Ошибка подключения к БД: {e}")
        return None


def get_or_create_user(telegram_id, username, first_name, last_name):
    """Получить или создать пользователя"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                INSERT INTO users (telegram_id, username, first_name, last_name)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (telegram_id) DO UPDATE SET
                username = EXCLUDED.username,
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name
                RETURNING id
            """, (telegram_id, username, first_name, last_name))
            user_id = cur.fetchone()['id']
            conn.commit()
            return user_id
    except Exception as e:
        print(f"Ошибка при создании пользователя: {e}")
        return None
    finally:
        conn.close()


def get_random_word_for_user(user_id):
    """Получить случайное слово для пользователя"""
    conn = get_db_connection()
    if not conn:
        return None

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT w.id, w.english_word, w.russian_translation
                FROM words w
                INNER JOIN user_words uw ON w.id = uw.word_id
                WHERE uw.user_id = %s AND uw.is_active = TRUE
                ORDER BY RANDOM()
                LIMIT 1
            """, (user_id,))
            return cur.fetchone()
    except Exception as e:
        print(f"Ошибка при получении слова: {e}")
        return None
    finally:
        conn.close()


def get_wrong_translations(correct_word_id, limit=3):
    """Получить неправильные варианты перевода"""
    conn = get_db_connection()
    if not conn:
        return []

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("""
                SELECT english_word 
                FROM words 
                WHERE id != %s 
                ORDER BY RANDOM() 
                LIMIT %s
            """, (correct_word_id, limit))
            return [row['english_word'] for row in cur.fetchall()]
    except Exception as e:
        print(f"Ошибка при получении неправильных слов: {e}")
        return []
    finally:
        conn.close()


def add_initial_words(user_id):
    """Добавить начальные слова пользователю"""
    conn = get_db_connection()
    if not conn:
        return

    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM words LIMIT 10")
            initial_words = cur.fetchall()
            for word in initial_words:
                cur.execute("""
                    INSERT INTO user_words (user_id, word_id)
                    VALUES (%s, %s)
                    ON CONFLICT (user_id, word_id) DO NOTHING
                """, (user_id, word[0]))
            conn.commit()
    except Exception as e:
        print(f"Ошибка при добавлении начальных слов: {e}")
    finally:
        conn.close()


def add_word_to_user(user_id, english_word, russian_translation):
    """Добавить новое слово пользователю"""
    conn = get_db_connection()
    if not conn:
        return False

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            # Сначала проверяем, есть ли слово в базе
            cur.execute("SELECT id FROM words WHERE english_word = %s", (english_word.lower(),))
            existing_word = cur.fetchone()

            if existing_word:
                word_id = existing_word['id']
            else:
                # Создаем новое слово
                cur.execute("""
                    INSERT INTO words (english_word, russian_translation)
                    VALUES (%s, %s)
                    RETURNING id
                """, (english_word.lower(), russian_translation.lower()))
                word_id = cur.fetchone()['id']

            # Добавляем связь пользователь-слово
            cur.execute("""
                INSERT INTO user_words (user_id, word_id)
                VALUES (%s, %s)
                ON CONFLICT (user_id, word_id) DO UPDATE SET is_active = TRUE
            """, (user_id, word_id))

            conn.commit()
            return True
    except Exception as e:
        print(f"Ошибка при добавлении слова: {e}")
        return False
    finally:
        conn.close()


def deactivate_user_word(user_id, word_id):
    """Удалить слово у пользователя (деактивировать)"""
    conn = get_db_connection()
    if not conn:
        return False

    try:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE user_words 
                SET is_active = FALSE 
                WHERE user_id = %s AND word_id = %s
            """, (user_id, word_id))
            conn.commit()
            return True
    except Exception as e:
        print(f"Ошибка при удалении слова: {e}")
        return False
    finally:
        conn.close()


def get_user_words_count(user_id):
    """Получить количество активных слов пользователя"""
    conn = get_db_connection()
    if not conn:
        return 0

    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) 
                FROM user_words 
                WHERE user_id = %s AND is_active = TRUE
            """, (user_id,))
            return cur.fetchone()[0]
    except Exception as e:
        print(f"Ошибка при подсчете слов: {e}")
        return 0
    finally:
        conn.close()


@bot.message_handler(commands=['start', 'cards'])
def start_bot(message):
    """Обработчик команды /start"""
    user_id = get_or_create_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.first_name,
        message.from_user.last_name
    )

    if not user_id:
        bot.send_message(message.chat.id, "Ошибка подключения к базе данных. Попробуйте позже.")
        return

    # Добавляем начальные слова, если у пользователя их нет
    if get_user_words_count(user_id) == 0:
        add_initial_words(user_id)
        welcome_text = """
Привет! 🎓 Добро пожаловать в бота для изучения английского!

Я помогу тебе учить английские слова. Вот что я умею:

• Показывать карточки с переводом
• Предлагать варианты ответов
• Добавлять новые слова
• Удалять слова из изучения

Начнем обучение! Выбери правильный перевод слова:
        """
        bot.send_message(message.chat.id, welcome_text.strip())
    else:
        bot.send_message(message.chat.id, "С возвращением! Продолжаем изучение слов! 📚")

    show_next_card(message, user_id)


def show_next_card(message, user_id):
    """Показать следующую карточку со словом"""
    word_data = get_random_word_for_user(user_id)

    if not word_data:
        bot.send_message(message.chat.id,
                         "У вас пока нет слов для изучения. Добавьте слова с помощью кнопки 'Добавить слово ➕'")
        return

    wrong_words = get_wrong_translations(word_data['id'], 3)
    all_words = [word_data['english_word']] + wrong_words
    random.shuffle(all_words)

    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    buttons = [types.KeyboardButton(word) for word in all_words]

    next_btn = types.KeyboardButton(Command.NEXT)
    add_word_btn = types.KeyboardButton(Command.ADD_WORD)
    delete_word_btn = types.KeyboardButton(Command.DELETE_WORD)
    my_words_btn = types.KeyboardButton(Command.MY_WORDS)

    buttons.extend([next_btn, add_word_btn, delete_word_btn, my_words_btn])
    markup.add(*buttons)

    question = f"Выбери перевод слова:\n🇷🇺 {word_data['russian_translation']}"
    bot.send_message(message.chat.id, question, reply_markup=markup)

    # Сохраняем данные о текущем слове для проверки ответа
    bot.register_next_step_handler(message, check_answer, user_id, word_data['english_word'],
                                   word_data['russian_translation'], word_data['id'])


def check_answer(message, user_id, correct_english, correct_russian, word_id):
    """Проверить ответ пользователя"""
    if message.text == Command.NEXT:
        show_next_card(message, user_id)
        return
    elif message.text == Command.ADD_WORD:
        bot.send_message(message.chat.id, "Введите слово на английском языке:")
        bot.register_next_step_handler(message, process_english_word, user_id)
        return
    elif message.text == Command.DELETE_WORD:
        if deactivate_user_word(user_id, word_id):
            bot.send_message(message.chat.id, f"Слово '{correct_english}' удалено из вашего списка изучения.")
        else:
            bot.send_message(message.chat.id, "Ошибка при удалении слова.")
        show_next_card(message, user_id)
        return
    elif message.text == Command.MY_WORDS:
        words_count = get_user_words_count(user_id)
        bot.send_message(message.chat.id, f"Вы изучаете {words_count} слов")
        show_next_card(message, user_id)
        return

    # Проверяем ответ
    if message.text == correct_english:
        response = f"✅ Правильно! 🎉\n{correct_english} - {correct_russian}"
    else:
        response = f"❌ Неправильно 😔\nПравильный ответ: {correct_english} - {correct_russian}"

    bot.send_message(message.chat.id, response)
    show_next_card(message, user_id)


def process_english_word(message, user_id):
    """Обработать английское слово при добавлении"""
    english_word = message.text.strip()
    if not english_word:
        bot.send_message(message.chat.id, "Слово не может быть пустым. Попробуйте еще раз:")
        bot.register_next_step_handler(message, process_english_word, user_id)
        return

    bot.send_message(message.chat.id, "Теперь введите перевод на русском:")
    bot.register_next_step_handler(message, process_russian_word, user_id, english_word)


def process_russian_word(message, user_id, english_word):
    """Обработать русский перевод при добавлении"""
    russian_translation = message.text.strip()
    if not russian_translation:
        bot.send_message(message.chat.id, "Перевод не может быть пустым. Попробуйте еще раз:")
        bot.register_next_step_handler(message, process_russian_word, user_id, english_word)
        return

    if add_word_to_user(user_id, english_word, russian_translation):
        words_count = get_user_words_count(user_id)
        bot.send_message(message.chat.id,
                         f"✅ Слово '{english_word}' успешно добавлено!\nТеперь вы изучаете {words_count} слов.")
    else:
        bot.send_message(message.chat.id, "❌ Произошла ошибка при добавлении слова. Попробуйте еще раз.")

    show_next_card(message, user_id)


@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    """Обработчик всех сообщений"""
    bot.send_message(message.chat.id, "Используйте кнопки для взаимодействия с ботом 😊")


if __name__ == '__main__':
    print("Бот запущен...")
    bot.infinity_polling()