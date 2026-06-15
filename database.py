import sqlite3


DB_NAME = "office_supplies.db"


def execute_sql_file(cursor, file_name):
    with open(file_name, "r", encoding="utf-8") as file:
        sql_script = file.read()

    cursor.executescript(sql_script)


def create_database():
    with sqlite3.connect(DB_NAME) as connection:
        cursor = connection.cursor()

        cursor.execute("PRAGMA foreign_keys = ON")

        execute_sql_file(cursor, "schema.sql")
        execute_sql_file(cursor, "seed_data.sql")

        connection.commit()

    print("База данных успешно создана и заполнена тестовыми данными.")


if __name__ == "__main__":
    create_database()