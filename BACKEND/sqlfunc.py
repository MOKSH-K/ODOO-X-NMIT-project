
import os
import re
import mysql.connector


def insertdata(
    host=None,
    user=None,
    password=None,
    database=None,
    table_name=None,
    data_dict=None,
    port=3306
):
    """
    Safely insert data into a MySQL table.
    Values are parameterized; identifiers are validated.
    """

    if not all([host, user, password, database]):
        raise ValueError("Database configuration is incomplete.")

    if not table_name or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
        raise ValueError("Invalid table name.")

    if not isinstance(data_dict, dict) or not data_dict:
        raise ValueError("Insert data must be a non-empty dictionary.")

    columns = list(data_dict.keys())

    for column in columns:
        if not isinstance(column, str) or not re.fullmatch(
            r"[A-Za-z_][A-Za-z0-9_]*", column
        ):
            raise ValueError("Invalid column name.")

    connection = None
    cursor = None

    try:
        connection = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            port=int(port),
            connection_timeout=10
        )

        cursor = connection.cursor()

        formatted_columns = ", ".join(
            f"`{column}`" for column in columns
        )
        placeholders = ", ".join(["%s"] * len(columns))

        query = (
            f"INSERT INTO `{table_name}` "
            f"({formatted_columns}) VALUES ({placeholders})"
        )

        values = [data_dict[column] for column in columns]

        cursor.execute(query, values)
        connection.commit()

        return True

    except mysql.connector.Error as err:
        if connection:
            connection.rollback()

        print(f"Database insert error: {err}")
        raise

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()
