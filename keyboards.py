from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def city_keyboard(cities_dict):
    builder = InlineKeyboardBuilder()
    for city_id, city_name in cities_dict.items():
        builder.add(InlineKeyboardButton(text=city_name, callback_data=f"city:{city_id}"))
    builder.adjust(1)
    return builder.as_markup()

def district_keyboard(city_id, districts_dict):
    builder = InlineKeyboardBuilder()
    for dist_id, dist_name in districts_dict.items():
        builder.add(InlineKeyboardButton(text=dist_name, callback_data=f"district:{city_id}:{dist_id}"))
    builder.adjust(1)
    return builder.as_markup()

def category_keyboard(city_id, dist_id, categories):
    builder = InlineKeyboardBuilder()
    for cat_key, cat_name in categories.items():
        builder.add(InlineKeyboardButton(
            text=cat_name,
            callback_data=f"category:{city_id}:{dist_id}:{cat_key}"
        ))
    builder.adjust(1)
    return builder.as_markup()