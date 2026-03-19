from __future__ import annotations

import os

import mysql.connector
from mysql.connector import MySQLConnection


CREATE_DATABASE_SQL = "CREATE DATABASE IF NOT EXISTS battery_data2"
USE_DATABASE_SQL = "USE battery_data2"
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS data (
    id INT AUTO_INCREMENT PRIMARY KEY,
    time TIME(6) NOT NULL,
    value FLOAT NOT NULL,
    unit VARCHAR(10) NOT NULL,
    cell INT NULL,
    temperaturgeber INT NULL
)
"""


def get_server_connection() -> MySQLConnection:
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
    )



def setup_database() -> None:
    connection = get_server_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute(CREATE_DATABASE_SQL)
            cursor.execute(USE_DATABASE_SQL)
            cursor.execute(CREATE_TABLE_SQL)
        connection.commit()
    finally:
        connection.close()


if __name__ == "__main__":
    setup_database()
    print("Database and table are ready.")
