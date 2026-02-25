import logging
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, ConversationHandler
from telegram.ext import MessageHandler, filters

# Настройка логирования
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    level=logging.INFO)
logger = logging.getLogger(__name__)

# База данных в памяти
games = {}

# ПОЛНЫЙ СПИСОК ВСЕХ КАРТ CLASH ROYALE (из ваших скриншотов)
CLASH_ROYALE_CARDS = [
    # Войска (Troops)
    "Лучницы", "Дракончик", "Шар", "Бандитка", "Варвары", "Летучие мыши",
    "Целительница-воин", "Боевой таран", "Подрывник", "Вышибала", 
    "Повозка с пушкой", "Заколдованный кабан", "Тёмный принц",
    "Гоблин с дротиками", "Электродракон", "Электрогигант", "Громовержец",
    "Элитные варвары", "Эликсирный голем", "Эликсирный големчик", "Капля эликсира",
    "Палач", "Огненная лучница", "Огненный дух", "Рыбак", "Летучка",
    "Гигант", "Гигантский скелет", "Гоблин-громила", "Банда гоблинов",
    "Гоблин-гигант", "Гоблины", "Голем", "Големчики", "Стражи",
    "Всадник на кабане", "Охотник", "Дух исцеления", "Ледяной голем",
    "Ледяной дух", "Ледяной колдун", "Пламенный дракон", "Рыцарь",
    "Адская гончая", "Адский щенок", "Дровосек", "Магический лучник",
    "Мегаминьон", "Мегарыцарь", "Мини-П.Е.К.К.А.", "Шахтёр", "Миньоны",
    "Орда миньонов", "Ведьмина бабушка", "Мушкетёр", "Ночная ведьма",
    "П.Е.К.К.А.", "Принц", "Принцесса", "Всадница на баране", 
    "Парень-разбойник", "Девушка-разбойница", "Королевский призрак",
    "Королевский гигант", "Королевские кабаны", "Королевские рекруты",
    "Скелеты", "Армия скелетов", "Бочка со скелетами", "Костяные драконы",
    "Спарки", "Гоблины-копейщики", "Три мушкетёра", "Валькирия",
    "Стенобои", "Ведьма", "Колдун", "Минигенераторы",
    
    # Атакующие здания
    "Башня-бомбёжка", "Пушка", "Адская башня", "Мортира", "Тесла", "Арбалет",
    
    # Пассивные здания
    "Хижина варваров", "Сборщик эликсира", "Печь", "Клетка с гоблином",
    "Гоблинский бур", "Хижина гоблинов", "Надгробие",
    
    # Заклинания
    "Стрелы", "Варварская бочка", "Землетрясение", "Огненный шар", "Заморозка",
    "Гигантский снежок", "Молния", "Яд", "Ракета", "Королевская почта",
    "Бревно", "Торнадо", "Разряд", "Гоблинская бочка", "Кладбище",
    
    # Чемпионы и легендарные (добавим для полноты)
    "Золотой рыцарь", "Королева лучниц", "Монах", "Скелет-король",
    "Архитектор", "Мастер клинка", "Феникс", "Чемпион арены"
]

# Удаляем дубликаты и сортируем
CLASH_ROYALE_CARDS = sorted(list(set(CLASH_ROYALE_CARDS)))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    await update.message.reply_text(
        "🎮 Добро пожаловать в игру 'Шпион: Clash Royale Edition'!\n\n"
        f"🏆 Загружено карт: {len(CLASH_ROYALE_CARDS)}\n\n"
        "Команды:\n"
        "/newgame - Создать новую игру\n"
        "/join - Присоединиться к игре\n"
        "/startgame - Начать игру (только создатель)\n"
        "/role - Узнать свою роль (карту)\n"
        "/cards - Показать все доступные карты\n"
        "/randomcard - Случайная карта\n"
        "/status - Статус игры\n"
        "/endgame - Завершить игру\n"
        "/guess [карта] - Шпион пытается угадать"
    )

async def newgame(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Создание новой игры"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if chat_id in games:
        await update.message.reply_text("❌ В этом чате уже есть активная игра!")
        return
    
    games[chat_id] = {
        'creator': user_id,
        'players': [user_id],
        'player_names': {user_id: update.effective_user.first_name},
        'roles': {},
        'spy_id': None,
        'game_started': False,
        'common_role': None
    }
    
    await update.message.reply_text(
        f"✅ Игра создана в мире Clash Royale!\n"
        f"Игроков: 1\n"
        f"Всего карт в игре: {len(CLASH_ROYALE_CARDS)}\n"
        f"Присоединяйтесь: /join"
    )

async def join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Присоединение к игре"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ В этом чате нет активной игры. Создайте её: /newgame")
        return
    
    game = games[chat_id]
    
    if game['game_started']:
        await update.message.reply_text("❌ Игра уже началась!")
        return
    
    if user_id in game['players']:
        await update.message.reply_text("❌ Вы уже в игре!")
        return
    
    game['players'].append(user_id)
    game['player_names'][user_id] = update.effective_user.first_name
    
    await update.message.reply_text(
        f"✅ Вы присоединились к игре!\n"
        f"Игроков: {len(game['players'])}"
    )

async def startgame(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало игры"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Нет активной игры!")
        return
    
    game = games[chat_id]
    
    if game['creator'] != user_id:
        await update.message.reply_text("❌ Только создатель игры может начать!")
        return
    
    if game['game_started']:
        await update.message.reply_text("❌ Игра уже началась!")
        return
    
    if len(game['players']) < 3:
        await update.message.reply_text("❌ Для игры нужно минимум 3 игрока!")
        return
    
    # Назначаем роли
    players = game['players'].copy()
    spy_id = random.choice(players)
    game['spy_id'] = spy_id
    
    # Выбираем случайную карту из Clash Royale для не-шпионов
    common_role = random.choice(CLASH_ROYALE_CARDS)
    game['common_role'] = common_role
    
    # Раздаём роли
    for player_id in players:
        if player_id == spy_id:
            game['roles'][player_id] = "🕵️ Шпион"
        else:
            game['roles'][player_id] = common_role
    
    game['game_started'] = True
    
    # Отправляем уведомление о начале
    await update.message.reply_text(
        f"🎮 Игра в Clash Royale началась!\n"
        f"Игроков: {len(players)}\n"
        f"Один из вас - шпион!\n"
        f"Остальным выпала карта: ???\n\n"
        f"Узнайте свою роль в ЛС: /role\n"
        f"Все карты: /cards"
    )
    
    # Отправляем личные сообщения с ролями
    for player_id in players:
        try:
            role = game['roles'][player_id]
            if player_id == spy_id:
                text = (
                    f"🕵️ ВАША РОЛЬ: ШПИОН\n\n"
                    f"Вы не знаете, какая карта выпала остальным!\n"
                    f"Всего в игре {len(CLASH_ROYALE_CARDS)} карт.\n"
                    f"Ваша задача - по описаниям догадаться, что это за карта.\n"
                    f"Не выдавайте себя!\n\n"
                    f"Команда для угадывания: /guess [название карты]"
                )
            else:
                text = (
                    f"🎴 ВАША КАРТА: {role}\n\n"
                    f"Вы - обладатель этой карты из Clash Royale!\n"
                    f"Описывайте её так, чтобы свои поняли, а шпион - нет.\n"
                    f"Не называйте карту прямо!"
                )
            
            await context.bot.send_message(
                chat_id=player_id,
                text=text
            )
        except Exception as e:
            logger.error(f"Не удалось отправить сообщение игроку {player_id}: {e}")

async def role(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Узнать свою роль (карту)"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Нет активной игры!")
        return
    
    game = games[chat_id]
    
    if not game['game_started']:
        await update.message.reply_text("❌ Игра ещё не началась!")
        return
    
    if user_id not in game['players']:
        await update.message.reply_text("❌ Вы не участвуете в игре!")
        return
    
    role = game['roles'][user_id]
    
    if user_id == game['spy_id']:
        await update.message.reply_text(
            f"🕵️ ВЫ - ШПИОН!\n\n"
            f"Остальным выпала какая-то карта из Clash Royale.\n"
            f"Всего карт: {len(CLASH_ROYALE_CARDS)}\n"
            f"Попробуйте угадать её по описаниям!\n"
            f"Используйте: /guess [название карты]"
        )
    else:
        await update.message.reply_text(
            f"🎴 ВАША КАРТА: {role}\n\n"
            f"Описывайте её, но не называйте прямо!"
        )

async def show_cards(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать все доступные карты"""
    # Разбиваем на части, чтобы не превысить лимит сообщения
    cards_per_page = 50
    total_pages = (len(CLASH_ROYALE_CARDS) + cards_per_page - 1) // cards_per_page
    
    page = 1
    if context.args and context.args[0].isdigit():
        page = min(int(context.args[0]), total_pages)
    
    start_idx = (page - 1) * cards_per_page
    end_idx = min(start_idx + cards_per_page, len(CLASH_ROYALE_CARDS))
    
    cards_list = "\n".join([f"• {card}" for card in CLASH_ROYALE_CARDS[start_idx:end_idx]])
    
    await update.message.reply_text(
        f"🏆 Карты Clash Royale (всего {len(CLASH_ROYALE_CARDS)}):\n"
        f"Страница {page}/{total_pages}\n\n"
        f"{cards_list}\n\n"
        f"Для др. страницы: /cards [номер]\n"
        f"Случайная карта: /randomcard"
    )

async def random_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать случайную карту"""
    card = random.choice(CLASH_ROYALE_CARDS)
    await update.message.reply_text(f"🎴 Случайная карта: {card}")

async def guess(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Шпион пытается угадать карту"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Нет активной игры!")
        return
    
    game = games[chat_id]
    
    if not game['game_started']:
        await update.message.reply_text("❌ Игра ещё не началась!")
        return
    
    if user_id != game['spy_id']:
        await update.message.reply_text("❌ Только шпион может угадывать!")
        return
    
    if not context.args:
        await update.message.reply_text(
            "❌ Напишите: /guess [название карты]\n"
            f"Пример: /guess {random.choice(CLASH_ROYALE_CARDS[:5])}"
        )
        return
    
    guess_text = ' '.join(context.args).strip().lower()
    common_role = game['common_role'].lower()
    
    # Проверяем на совпадение (частичное или полное)
    if (guess_text == common_role or 
        guess_text in common_role or 
        common_role in guess_text):
        
        await update.message.reply_text(
            f"✅ Шпион угадал! Это была карта: {game['common_role']}\n\n"
            f"🎉 Шпион победил!"
        )
        
        # Показываем результаты
        await endgame(update, context)
    else:
        # Показываем похожие карты для подсказки
        similar_cards = [card for card in CLASH_ROYALE_CARDS[:10] 
                        if any(word in card.lower() for word in guess_text.split())]
        
        similar_text = ""
        if similar_cards:
            similar_text = "\n\nПохожие карты:\n" + "\n".join([f"• {card}" for card in similar_cards[:3]])
        
        await update.message.reply_text(
            f"❌ Неправильно! Это не {guess_text}\n"
            f"Продолжайте обсуждение.{similar_text}"
        )

async def endgame(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Завершение игры"""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Нет активной игры!")
        return
    
    game = games[chat_id]
    
    if game['creator'] != user_id and user_id != game['spy_id']:
        await update.message.reply_text("❌ Только создатель или шпион могут завершить игру!")
        return
    
    # Показываем результаты
    spy_name = game['player_names'].get(game['spy_id'], "Неизвестно")
    
    players_info = []
    for player_id in game['players']:
        name = game['player_names'].get(player_id, "Неизвестно")
        role = game['roles'].get(player_id, "Неизвестно")
        if player_id == game['spy_id']:
            players_info.append(f"• {name}: 🕵️ ШПИОН")
        else:
            players_info.append(f"• {name}: 🎴 {role}")
    
    await update.message.reply_text(
        f"🎮 ИГРА ЗАВЕРШЕНА!\n\n"
        f"🎴 Загаданная карта: {game['common_role']}\n"
        f"🕵️ Шпион: {spy_name}\n\n"
        f"Все игроки:\n" + "\n".join(players_info)
    )
    
    # Удаляем игру
    del games[chat_id]

async def game_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статус игры"""
    chat_id = update.effective_chat.id
    
    if chat_id not in games:
        await update.message.reply_text("❌ Нет активной игры!")
        return
    
    game = games[chat_id]
    
    players_list = []
    for player_id in game['players']:
        name = game['player_names'].get(player_id, "Неизвестно")
        players_list.append(f"• {name}")
    
    status = "🔴 Игра не начата" if not game['game_started'] else "🟢 Игра идёт"
    
    await update.message.reply_text(
        f"📊 СТАТУС ИГРЫ Clash Royale:\n"
        f"{status}\n"
        f"Игроков: {len(game['players'])}\n"
        f"Загадана карта: {'???' if not game['game_started'] else game['common_role']}\n"
        f"Шпион: {'???' if not game['game_started'] else game['player_names'].get(game['spy_id'], '???')}\n\n"
        f"Участники:\n" + "\n".join(players_list)
    )

def main():
    """Запуск бота"""
    # Вставьте сюда ваш токен
    application = Application.builder().token('7982880875:AAFHNp6c2Ab8XI5ggl7VidF-nJbwqUud8qA').build()
    
    # Регистрируем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("newgame", newgame))
    application.add_handler(CommandHandler("join", join))
    application.add_handler(CommandHandler("startgame", startgame))
    application.add_handler(CommandHandler("role", role))
    application.add_handler(CommandHandler("cards", show_cards))
    application.add_handler(CommandHandler("randomcard", random_card))
    application.add_handler(CommandHandler("status", game_status))
    application.add_handler(CommandHandler("endgame", endgame))
    application.add_handler(CommandHandler("guess", guess))
    
    # Запускаем бота
    print("🎮 Clash Royale Spy Bot запущен...")
    print(f"✅ Загружено карт Clash Royale: {len(CLASH_ROYALE_CARDS)}")
    print("\n📋 Первые 10 карт:")
    for i, card in enumerate(CLASH_ROYALE_CARDS[:10], 1):
        print(f"   {i}. {card}")
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()