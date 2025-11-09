from pymongo import MongoClient
from datetime import datetime, timedelta
import json

client = MongoClient("mongodb://localhost:27017/")
db = client["my_database"]
collection = db["user_events"]
archived_collection = db["archived_users"]  # Добавление своей коллекции для архивированных пользователей

# Текущая дата для ежедневной работы
current_date = datetime.now()

# Вычисление даты для фильтрации
# Регистрация более 30 дней назад
registration_threshold = current_date - timedelta(days=30)
# Отсутствие активности последние 14 дней
activity_threshold = current_date - timedelta(days=14)

# Агрегация с группировкой и фильтрацией
users_to_archive = collection.aggregate([
    {
        # Фильтрация по дате регистрации
        "$match": {
            "user_info.registration_date": {"$lt": registration_threshold}
        }
    },
    {
        # Группировка по user_id
        "$group": {
            "_id": "$user_id",
            "last_activity": {"$max": "$event_time"},
            "user_data": {"$first": "$$ROOT"}  # Сохраняем полные данные пользователя
        }
    },
    {
        # Фильтрация по последней активности
        "$match": {
            "last_activity": {"$lt": activity_threshold}
        }
    }
])

# Списки для хранения информации о заархивированных пользователях
archived_users = []  # Все данные пользователей
archived_user_ids = []  # Только ID пользователей для отчета

# Перемещение пользователей в архивную коллекцию
for user in users_to_archive:
    user_data = user["user_data"]  # Извлечение всех данных пользователя

    # Вставка пользователя в архивную коллекцию
    archived_collection.insert_one(user_data)

    # Удаление информации из основной коллекции, имитируя перемещение данных
    collection.delete_many({"user_id": user_data["user_id"]})

    # Сохранение информации для отчета
    archived_users.append(user_data)
    archived_user_ids.append(user_data["user_id"])

# Формирование отчета в формате JSON
report = {
    "date": current_date.strftime("%Y-%m-%d"),  # Дата в формате YYYY-MM-DD
    "archived_users_count": len(archived_user_ids),  # Количество заархивированных пользователей
    "archived_user_ids": archived_user_ids  # Список ID заархивированных пользователей
}

# Сохранение отчета в формате JSON с названием по дате
filename = f"{current_date.strftime('%Y-%m-%d')}.json"  # Формат имени файла: YYYY-MM-DD.json
with open(filename, 'w', encoding='utf-8') as f:
    json.dump(report, f, indent=2, ensure_ascii=False, default=str)

# Вывод информации о выполнении операции
print(f"✅ Архивация завершена. Заархивировано пользователей: {len(archived_user_ids)}")
print(f"📄 Отчет сохранен в файл: {filename}")

# Закрытие соединения с базой данныx
client.close()