import requests
import json
import subprocess
import os

def fetch_and_block_domains():
    # URL удален, скачивание списков отключено
    url = "" 
    print("Автоматическое скачивание списка блокировки доменов отключена.")

    # Путь к конфигу Unbound
    config_file = "/etc/unbound/blocked-domains.conf"
    
    # Просто создаем пустой файл или файл с комментарием
    # Это гарантирует, что никакие домены не будут заблокированы
    try:
        # Проверка наличия директории
        if os.path.exists(os.path.dirname(config_file)):
            with open(config_file, "w") as f:
                f.write("# Блокировка доменов отключена. Файл пуст.\n")
            print(f"Файл конфигурации {config_file} очищен (безопасный режим).")
        else:
            print(f"Директория для {config_file} не найдена, пропуск.")
            return

    except IOError as e:
        print(f"Ошибка при записи файла конфигурации: {e}")
        return

    # Перезагружаем Unbound, чтобы применить пустой список (снять блокировки, если были)
    try:
        subprocess.run(["systemctl", "reload", "unbound"], check=True)
        print("Unbound успешно перезагружен. Ограничения сняты.")
    except subprocess.CalledProcessError as e:
        print(f"Ошибка перезагрузки Unbound: {e}")
    except FileNotFoundError:
        print("Команда systemctl не найдена (не Linux systemd?).")

if __name__ == "__main__":
    fetch_and_block_domains()