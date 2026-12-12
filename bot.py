import asyncio
import logging
import os
import json
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ErrorEvent

# Импорт наших модулей
from database import init_db, get_places, add_place
from keyboards import city_keyboard, district_keyboard, category_keyboard

# --- НАСТРОЙКА ЛОГИРОВАНИЯ ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# --- ЗАГРУЗКА ДАННЫХ ---
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

with open("config.json", "r", encoding="utf-8") as f:
    config = json.load(f)

ADMIN_IDS = config.get("admin_ids", [])

# ⚠️ СЮДА ВСТАВЬ СВОЮ ССЫЛКУ ИЗ GITHUB PAGES!
YOUR_GITHUB_PAGES_URL = "https://uony.github.io/OP_KR/" 

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

CITIES = {"spb": "Санкт-Петербург", "msk": "Москва"}
DISTRICTS = {
    "spb": {"central": "Центральный", "admiral": "Адмиралтейский", "petro": "Петроградский"},
    "msk": {"arbat": "Арбат", "tverskoy": "Тверской", "khamovniki": "Хамовники"}
}

# --- СОСТОЯНИЯ ДЛЯ АДМИН-ПАНЕЛИ (FSM) ---
class AddPlace(StatesGroup):
    city = State()
    district = State()
    category = State()
    name = State()
    address = State()
    description = State()
    photo_url = State()
    coords = State()

# --- ГЛОБАЛЬНЫЙ ОБРАБОТЧИК ОШИБОК ---
@dp.error()
async def error_handler(event: ErrorEvent):
    logger.error(f"Критическая ошибка: {event.exception}", exc_info=True)

# ==========================================
# ПОЛЬЗОВАТЕЛЬСКИЕ КОМАНДЫ
# ==========================================

@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Привет! Я помогу выбрать интересное место. Выбери город:",
        reply_markup=city_keyboard(CITIES)
    )

@dp.callback_query(F.data.startswith("city:"))
async def process_city(callback: CallbackQuery):
    city_id = callback.data.split(":")[1]
    await callback.message.edit_text(
        f"Город: {CITIES[city_id]}\nТеперь выбери район:",
        reply_markup=district_keyboard(city_id, DISTRICTS[city_id])
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("district:"))
async def process_district(callback: CallbackQuery):
    parts = callback.data.split(":")
    city_id, dist_id = parts[1], parts[2]
    await callback.message.edit_text(
        f"Город: {CITIES[city_id]}\nРайон: {DISTRICTS[city_id][dist_id]}\nВыбери категорию:",
        reply_markup=category_keyboard(city_id, dist_id, config["categories"])
    )
    await callback.answer()

@dp.callback_query(F.data.startswith("category:"))
async def process_category(callback: CallbackQuery):
    parts = callback.data.split(":")
    city_id, dist_id, category_key = parts[1], parts[2], parts[3]
    
    city_name = CITIES[city_id]
    dist_name = DISTRICTS[city_id][dist_id]
    
    places = await get_places(city_name, dist_name, category_key)
    
    if not places:
        await callback.message.edit_text(
            f"В районе {dist_name} ({city_name}) пока нет мест в категории «{config['categories'][category_key]}».\n"
            "Если ты администратор, добавь место через команду /admin."
        )
        await callback.answer()
        return

    await callback.message.edit_text("Вот что я нашел:")
    
    for place in places:
        name, address, description, photo_url, lat, lon = place
        
        text = f"📍 *{name}*\n"
        if address: text += f"🏠 Адрес: {address}\n"
        if description: text += f"📝 {description}\n"
            
        builder = InlineKeyboardBuilder()
        map_url = f"{YOUR_GITHUB_PAGES_URL}?lat={lat}&lon={lon}"
        builder.add(InlineKeyboardButton(text="🗺 Показать на карте", web_app=WebAppInfo(url=map_url)))
            
        await callback.message.answer(text, parse_mode="Markdown", reply_markup=builder.as_markup())
        
    await callback.answer()

# ==========================================
# АДМИН-ПАНЕЛЬ (ДОБАВЛЕНИЕ МЕСТ)
# ==========================================

@dp.message(Command("admin"))
async def admin_start(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав для этой команды.")
        return
    
    await state.clear()
    await message.answer("Давай добавим новое место!\nВведи город (например, Санкт-Петербург):")
    await state.set_state(AddPlace.city)

@dp.message(AddPlace.city)
async def admin_city(message: Message, state: FSMContext):
    await state.update_data(city=message.text)
    await message.answer("Введи район (например, Центральный):")
    await state.set_state(AddPlace.district)

@dp.message(AddPlace.district)
async def admin_district(message: Message, state: FSMContext):
    await state.update_data(district=message.text)
    await message.answer("Введи категорию (cafe, museum, park, attraction):")
    await state.set_state(AddPlace.category)

@dp.message(AddPlace.category)
async def admin_category(message: Message, state: FSMContext):
    cat = message.text.lower()
    if cat not in config["categories"]:
        await message.answer("Ошибка! Введи одно из: cafe, museum, park, attraction")
        return
    await state.update_data(category=cat)
    await message.answer("Введи название места:")
    await state.set_state(AddPlace.name)

@dp.message(AddPlace.name)
async def admin_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Введи адрес:")
    await state.set_state(AddPlace.address)

@dp.message(AddPlace.address)
async def admin_address(message: Message, state: FSMContext):
    await state.update_data(address=message.text)
    await message.answer("Введи краткое описание:")
    await state.set_state(AddPlace.description)

@dp.message(AddPlace.description)
async def admin_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await message.answer("Введи ссылку на фото (или напиши 'нет'):")
    await state.set_state(AddPlace.photo_url)

@dp.message(AddPlace.photo_url)
async def admin_photo(message: Message, state: FSMContext):
    await state.update_data(photo_url=message.text)
    await message.answer("Введи координаты через запятую (Широта, Долгота).\nПример: 59.9343, 30.3351")
    await state.set_state(AddPlace.coords)

@dp.message(AddPlace.coords)
async def admin_coords(message: Message, state: FSMContext):
    try:
        lat_str, lon_str = message.text.split(",")
        lat, lon = float(lat_str.strip()), float(lon_str.strip())
    except ValueError:
        await message.answer("Ошибка формата! Введи два числа через запятую. Попробуй еще раз:")
        return

    data = await state.get_data()
    await add_place(
        data['city'], data['district'], data['category'], 
        data['name'], data['address'], data['description'], 
        data['photo_url'], lat, lon
    )
    
    await message.answer(f"✅ Место «{data['name']}» успешно добавлено в базу!")
    await state.clear()

# ==========================================
# ЗАПУСК
# ==========================================
async def main():
    await init_db()
    logger.info("Бот запущен и готов к работе!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
