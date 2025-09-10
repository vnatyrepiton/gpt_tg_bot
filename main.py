import logging
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import  CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import default_state, State, StatesGroup
from aiogram.types import (CallbackQuery, InlineKeyboardButton,
                           InlineKeyboardMarkup, Message)
from aiogram.fsm.storage.memory import MemoryStorage
from openai import OpenAI

TOKEN = 'telegram_token'
OPENAI_API_KEY = 'open_api_token'

storage = MemoryStorage()
bot = Bot(TOKEN)
dp = Dispatcher(storage=storage)
logging.basicConfig(level=logging.INFO)


class FSMFillForm(StatesGroup):
    text_process = State()
    image_process = State()


client = OpenAI(api_key=OPENAI_API_KEY)


def get_main_menu_keyboard():
    buttons = [
        [InlineKeyboardButton(text='Текстовый запрос', callback_data='text_prompt'),
         InlineKeyboardButton(text='Генерация изображения', callback_data='image_prompt')]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_back_keyboard():
    button = [InlineKeyboardButton(text='↩️ Назад в меню', callback_data='back_to_menu')]
    return InlineKeyboardMarkup(inline_keyboard=[button])


@dp.message(CommandStart())
@dp.callback_query(F.data == 'back_to_menu')
async def show_main_menu(update: Message | CallbackQuery, state: FSMContext):
    if isinstance(update, CallbackQuery):
        await update.answer()
        message = update.message
    else:
        message = update

    await message.answer(
        "Главное меню:",
        reply_markup=get_main_menu_keyboard()
    )
    await state.set_state(default_state)


@dp.callback_query(F.data == "text_prompt")
async def start_text_mode(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "📝 Режим текстовых запросов\n\nВведите ваш запрос:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(FSMFillForm.text_process)
    await callback.answer()


@dp.callback_query(F.data == "image_prompt")
async def start_image_mode(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "🎨 Режим генерации изображений\n\nВведите описание изображения:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(FSMFillForm.image_process)
    await callback.answer()


@dp.message(StateFilter(FSMFillForm.text_process))
async def handle_text_request(message: Message):
    try:
        processing_msg = await message.answer("🔄 Обрабатываю запрос...")

        response = client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[{"role": "user", "content": message.text}],
            max_tokens=1000
        )

        await bot.delete_message(chat_id=message.chat.id, message_id=processing_msg.message_id)
        await message.answer(
            response.choices[0].message.content,
            reply_markup=get_back_keyboard()
        )
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        await message.answer(
            "⚠️ Ошибка обработки запроса",
            reply_markup=get_back_keyboard()
        )


@dp.message(StateFilter(FSMFillForm.image_process))
async def handle_image_request(message: Message):
    try:
        processing_msg = await message.answer("🔄 Генерирую изображение...")

        response = client.images.generate(
            model="dall-e-3",
            prompt=message.text,
            size="1024x1024",
            quality="standard",
            n=1
        )

        await bot.delete_message(chat_id=message.chat.id, message_id=processing_msg.message_id)
        await message.answer_photo(
            response.data[0].url,
            caption="Ваше изображение готово!",
            reply_markup=get_back_keyboard()
        )
    except Exception as e:
        logging.error(f"Ошибка: {e}")
        await message.answer(
            "⚠️ Ошибка генерации изображения",
            reply_markup=get_back_keyboard()
        )


async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())