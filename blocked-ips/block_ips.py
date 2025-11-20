import subprocess
import requests
import time
import os
import shutil
from datetime import datetime

# Определение директории логов
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(os.path.dirname(SCRIPT_DIR), "logs")
LOG_FILE = os.path.join(LOG_DIR, f"block-ips-run-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log")
IPSET_RULES_FILE = os.path.join(LOG_DIR, f"ipset_rules-{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.txt")

# Создание директории логов, если не существует
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)
    os.chmod(LOG_DIR, 0o755)

# Функция для логирования
def log_to_file(message):
    try:
        with open(LOG_FILE, "a") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {message}\n")
    except Exception as e:
        print(f"Ошибка записи лога: {e}")

def setup_ipset():
    desired_maxelem = 2097152
    set_name = 'blocked_ips'
    
    # Создаем ipset (список), но НЕ добавляем правило блокировки (DROP) в iptables
    result = subprocess.run(['sudo', 'ipset', 'list', '-t', set_name], capture_output=True, text=True)
    if result.returncode == 0:
        # Проверка параметров существующего сета
        header_line = [line for line in result.stdout.splitlines() if line.startswith('Header:')][0]
        try:
            current_maxelem = int(header_line.split('maxelem ')[1].split()[0])
        except IndexError:
            current_maxelem = 0

        if current_maxelem < desired_maxelem or 'hash:net' not in header_line:
            subprocess.run(['sudo', 'ipset', 'destroy', set_name], capture_output=True)
            subprocess.run(['sudo', 'ipset', 'create', set_name, 'hash:net', 'maxelem', str(desired_maxelem)], capture_output=True)
        else:
            subprocess.run(['sudo', 'ipset', 'flush', set_name], capture_output=True)
    else:
        subprocess.run(['sudo', 'ipset', 'create', set_name, 'hash:net', 'maxelem', str(desired_maxelem)], capture_output=True)
    
    # Мы убрали строки с iptables ... -j DROP, чтобы не блокировать трафик
    print("Настройка списка IP выполнена (блокировка отключена).")

def block_ips(ip_list):
    setup_ipset()
    new_ips = [ip.strip() for ip in ip_list if ip.strip()]
    
    if not new_ips:
        message = "Список IP пуст (безопасный режим)"
        print(message)
        log_to_file(message)
        return
    
    # Создание временного файла (для примера, если вы решите добавить свои IP)
    temp_ipset_file = "/tmp/ipset_rules.txt"
    try:
        with open(temp_ipset_file, "w") as f:
            for ip in new_ips:
                f.write(f"add blocked_ips {ip} -exist\n")
    except IOError as e:
        message = f"Ошибка записи временного файла: {e}"
        print(message)
        log_to_file(message)
        return
    
    try:
        with open(temp_ipset_file, "r") as f:
            input_data = f.read()
        result = subprocess.run(['sudo', 'ipset', 'restore'], input=input_data, text=True, capture_output=True)
    except Exception as e:
         message = f"Ошибка выполнения ipset restore: {e}"
         print(message)
         log_to_file(message)
         return

    # Очистка временного файла
    if os.path.exists(temp_ipset_file):
        os.remove(temp_ipset_file)
    
    message = f"Обработано {len(new_ips)} IP (добавлены в список, но не заблокированы)"
    print(message)
    log_to_file(message)

def fetch_and_block_ips(url):
    # В этой версии мы не скачиваем список блокировки сервисов
    print("Функция автоматического скачивания списка блокировки отключена.")
    return 0.0

if __name__ == "__main__":
    # URL убран, чтобы не загружать список блокировки сервисов
    url = "" 
    
    # Просто инициализируем структуру без блокировки
    setup_ipset()
    
    print(f"✅ Скрипт выполнен в безопасном режиме. Сервисы не заблокированы.")
    print(f"📝 Лог сохранён в {LOG_FILE}")