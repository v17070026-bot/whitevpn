import asyncio
import subprocess
import json
import os
import glob
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, FSInputFile

# Загрузка конфигурации
try:
    with open('/etc/block-ips/bot_config.json', 'r') as f:
        bot_config = json.load(f)
    BOT_TOKEN = bot_config['BOT_TOKEN']
    ADMIN_ID = bot_config['ADMIN_ID']

    with open('/etc/block-ips/config', 'r') as f:
        for line in f:
            if line.startswith('INSTALL_DIR='):
                INSTALL_DIR = line.split('=')[1].strip().strip('"').strip("'")
                break
        else:
            raise ValueError("INSTALL_DIR not found in /etc/block-ips/config")
except Exception as e:
    print(f"Ошибка загрузки конфигурации: {e}")
    exit(1)

# Определение директории логов - ИСПРАВЛЕНО
LOG_DIR = os.path.join(INSTALL_DIR, "logs")  # Изменено с os.path.dirname(INSTALL_DIR)
LOG_FILE = os.path.join(LOG_DIR, f"bot-run-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log")

# Функция для логирования
def log_to_file(message):
    try:
        if not os.path.exists(LOG_DIR):
            os.makedirs(LOG_DIR)
        with open(LOG_FILE, "a") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {message}\n")
    except Exception as e:
        print(f"Ошибка записи лога: {e}")

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Создание клавиатуры
def get_main_menu():
    key = [
        [KeyboardButton(text='🔄 Обновить IP и домены')],
        [KeyboardButton(text='🛑 Отключить защиту'), KeyboardButton(text='🛡️ Включить защиту')],
        [KeyboardButton(text='♻️ Перезапустить сервисы')],
        [KeyboardButton(text='📊 Состояние сервера'), KeyboardButton(text='📥 Скачать логи')]
    ]
    return ReplyKeyboardMarkup(keyboard=key, resize_keyboard=True)

# Проверка прав администратора
async def is_admin(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔️ Доступ запрещён. Вы не администратор.")
        log_to_file(f"Неавторизованный доступ: ID {message.from_user.id}, Username: @{message.from_user.username}")
        return False
    return True

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    if not await is_admin(message):
        return
    await message.answer(
        "👋 Добро пожаловать! \n"
        "🤖 Бот управления защитой WhiteVPN готов к работе.\n"
        "Инструкции: https://github.com/anten-ka/whitevpn\n\n"
        "Выберите действие в меню ниже:", 
        reply_markup=get_main_menu()
    )
    log_to_file(f"Админ {message.from_user.id} запустил бота")

@dp.message(lambda m: m.text == "🔄 Обновить IP и домены")
async def update_all(message: types.Message):
    if not await is_admin(message):
        return
    await message.answer("⏳ Начинаю обновление списков IP и доменов...")
    log_to_file("Обновление IP и доменов")

    # Обновление IP
    ip_script = f"{INSTALL_DIR}/block_ips.py"
    if os.path.exists(ip_script):
        try:
            result = subprocess.run(
                [f"{INSTALL_DIR}/venv/bin/python3", ip_script],
                capture_output=True, text=True, timeout=300
            )
            if result.returncode == 0:
                await message.answer(f"✅ Обновление IP завершено:\n{result.stdout[:1000]}...")  # Ограничение длины
                log_to_file("Обновление IP завершено")
            else:
                await message.answer(f"⚠️ Ошибка обновления IP:\n{result.stderr[:1000]}")
                log_to_file(f"Ошибка обновления IP: {result.stderr}")
        except subprocess.TimeoutExpired:
            await message.answer("❌ Таймаут обновления IP (5 минут)")
            log_to_file("Таймаут обновления IP")
        except Exception as e:
            await message.answer(f"❌ Исключение при обновлении IP: {e}")
            log_to_file(f"Исключение при обновлении IP: {e}")
    else:
        await message.answer(f"❌ Файл {ip_script} не найден.")
        log_to_file(f"Файл {ip_script} не найден")

    # Обновление доменов
    domain_script = f"{INSTALL_DIR}/blocked-domains/block_domains.py"
    if os.path.exists(domain_script):
        try:
            result = subprocess.run(
                [f"{INSTALL_DIR}/venv/bin/python3", domain_script],
                capture_output=True, text=True, timeout=300
            )
            if result.returncode == 0:
                await message.answer(f"✅ Обновление доменов завершено:\n{result.stdout[:1000]}...")
                log_to_file("Обновление доменов завершено")
            else:
                await message.answer(f"⚠️ Ошибка обновления доменов:\n{result.stderr[:1000]}")
                log_to_file(f"Ошибка обновления доменов: {result.stderr}")
        except subprocess.TimeoutExpired:
            await message.answer("❌ Таймаут обновления доменов (5 минут)")
            log_to_file("Таймаут обновления доменов")
        except Exception as e:
            await message.answer(f"❌ Исключение при обновлении доменов: {e}")
            log_to_file(f"Исключение при обновлении доменов: {e}")
    else:
        await message.answer(f"❌ Файл {domain_script} не найден.")
        log_to_file(f"Файл {domain_script} не найден")

@dp.message(lambda m: m.text == "🛑 Отключить защиту")
async def disable_blocking(message: types.Message):
    if not await is_admin(message):
        return
    await message.answer("🔓 Отключение защиты...")
    log_to_file("Отключение защиты")

    commands = [
        ["iptables", "-D", "OUTPUT", "-m", "set", "--match-set", "blocked_ips", "dst", "-j", "DROP"],
        ["systemctl", "stop", "unbound"],
        ["systemctl", "stop", "block-ips.service"],
        ["systemctl", "stop", "block-domains.service"],
        ["sh", "-c", "echo 'nameserver 8.8.8.8' > /etc/resolv.conf"]
    ]
    
    errors = []
    for cmd in commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            # Пропускаем ошибку iptables, если правило не существует
            if result.returncode != 0 and "iptables" not in cmd[0]:
                errors.append(f"{' '.join(cmd)}: {result.stderr}")
        except subprocess.TimeoutExpired:
            errors.append(f"{' '.join(cmd)}: timeout")
        except Exception as e:
            errors.append(f"{' '.join(cmd)}: {e}")
    
    if errors:
        await message.answer(f"⚠️ Частичные ошибки:\n" + "\n".join(errors[:3]))
    
    await message.answer("🚫 Защита успешно отключена.")
    log_to_file("Защита отключена")

@dp.message(lambda m: m.text == "🛡️ Включить защиту")
async def enable_blocking(message: types.Message):
    if not await is_admin(message):
        return
    await message.answer("🔒 Включение защиты...")
    log_to_file("Включение защиты")

    commands = [
        ["sh", "-c", "echo 'nameserver 127.0.0.1' > /etc/resolv.conf"],
        ["systemctl", "start", "unbound"],
        ["iptables", "-C", "OUTPUT", "-m", "set", "--match-set", "blocked_ips", "dst", "-j", "DROP"],
        ["iptables", "-A", "OUTPUT", "-m", "set", "--match-set", "blocked_ips", "dst", "-j", "DROP"],
        ["systemctl", "start", "block-ips.service"],
        ["systemctl", "start", "block-domains.service"]
    ]
    
    errors = []
    for cmd in commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            # Пропускаем ошибку проверки iptables (-C)
            if result.returncode != 0 and cmd[1] != "-C":
                errors.append(f"{' '.join(cmd)}: {result.stderr}")
        except subprocess.TimeoutExpired:
            errors.append(f"{' '.join(cmd)}: timeout")
        except Exception as e:
            errors.append(f"{' '.join(cmd)}: {e}")
    
    if errors:
        await message.answer(f"⚠️ Частичные ошибки:\n" + "\n".join(errors[:3]))
        log_to_file(f"Ошибки включения защиты: {errors}")
    else:
        await message.answer("✅ Защита успешно активирована.")
        log_to_file("Защита включена")

@dp.message(lambda m: m.text == "♻️ Перезапустить сервисы")
async def restart_services(message: types.Message):
    if not await is_admin(message):
        return
    await message.answer("🔄 Перезапуск Unbound и iptables...")
    log_to_file("Перезапуск Unbound и iptables")

    commands = [
        ["systemctl", "restart", "unbound"],
        ["iptables", "-D", "OUTPUT", "-m", "set", "--match-set", "blocked_ips", "dst", "-j", "DROP"],
        ["iptables", "-A", "OUTPUT", "-m", "set", "--match-set", "blocked_ips", "dst", "-j", "DROP"]
    ]
    
    errors = []
    for cmd in commands:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            if result.returncode != 0 and "iptables" not in cmd[0]:
                errors.append(f"{' '.join(cmd)}: {result.stderr}")
        except subprocess.TimeoutExpired:
            errors.append(f"{' '.join(cmd)}: timeout")
        except Exception as e:
            errors.append(f"{' '.join(cmd)}: {e}")
    
    if errors:
        await message.answer(f"⚠️ Частичные ошибки:\n" + "\n".join(errors[:3]))
    else:
        await message.answer("🚀 Сервисы успешно перезапущены.")
        log_to_file("Сервисы перезапущены")

@dp.message(lambda m: m.text == "📊 Состояние сервера")
async def server_status(message: types.Message):
    if not await is_admin(message):
        return
    await message.answer("🔎 Сбор информации о состоянии сервера...")
    log_to_file("Запрос состояния сервера")

    cmds = [
        ["uptime", "-p"],
        ["df", "-h", "/"],
        ["free", "-h"],
        ["systemctl", "is-active", "unbound"],
        ["systemctl", "is-active", "block-ips.service"],
        ["systemctl", "is-active", "block-domains.service"]
    ]
    
    report_parts = []
    for cmd in cmds:
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            cmd_str = ' '.join(cmd)
            if result.returncode == 0:
                report_parts.append(f"✅ <b>{cmd_str}:</b>\n<code>{result.stdout.strip()}</code>\n")
            else:
                report_parts.append(f"❌ <b>{cmd_str}:</b>\n<code>Ошибка: {result.stderr.strip()}</code>\n")
        except Exception as e:
            report_parts.append(f"⚠️ <b>{' '.join(cmd)}:</b>\n<code>Исключение: {e}</code>\n")
    
    report = "\n".join(report_parts)
    await message.answer(f"📊 <b>Состояние сервера:</b>\n\n{report}", parse_mode="HTML")
    log_to_file("Состояние сервера отправлено")

@dp.message(lambda m: m.text == "📥 Скачать логи")
async def send_logs(message: types.Message):
    if not await is_admin(message):
        return
    await message.answer("🗂 Подготовка логов...")
    log_to_file("Запрошена отправка логов")

    try:
        if not os.path.exists(LOG_DIR):
            await message.answer("❌ Директория логов не существует")
            return
            
        log_files = sorted(
            [f for f in os.listdir(LOG_DIR) if f.startswith("bot-run") and f.endswith(".log")],
            reverse=True
        )
        if not log_files:
            await message.answer("📂 Логи не найдены.")
            return

        log_path = os.path.join(LOG_DIR, log_files[0])
        if os.path.getsize(log_path) == 0:
            await message.answer("📂 Лог файл пуст")
            return
            
        await message.answer_document(FSInputFile(log_path), caption="📝 Ваш лог файл")
        log_to_file("Логи отправлены")
    except Exception as e:
        await message.answer(f"❌ Ошибка отправки логов: {e}")
        log_to_file(f"Ошибка отправки логов: {e}")

async def main():
    try:
        # Проверка доступности бота
        me = await bot.get_me()
        print(f"Бот @{me.username} запущен успешно")
        log_to_file(f"Бот @{me.username} запущен")
        
        # Удаляем вебхук перед поллингом
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    except Exception as e:
        print(f"Ошибка запуска бота: {e}")
        log_to_file(f"Ошибка запуска бота: {e}")

if __name__ == "__main__":
    asyncio.run(main())