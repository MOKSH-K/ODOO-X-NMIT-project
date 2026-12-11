
import os
import mysql.connector


def create_tables():
    connection = None
    cursor = None

    try:
        connection = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST"),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
            database=os.getenv("MYSQL_DATABASE"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            connection_timeout=10
        )

        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS UserAndAuth (
                Employee_ID INT PRIMARY KEY,
                Email VARCHAR(100) UNIQUE NOT NULL,
                UserRole VARCHAR(50) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                email_ver BOOLEAN DEFAULT FALSE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS EMPprof (
                Employee_ID INT PRIMARY KEY,
                Name VARCHAR(100) NOT NULL,
                Department VARCHAR(100),
                Designation VARCHAR(100),
                Phone_no BIGINT,
                DOJ DATE,
                FOREIGN KEY (Employee_ID)
                    REFERENCES UserAndAuth(Employee_ID)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS AttendanceLogs (
                Log_ID INT AUTO_INCREMENT PRIMARY KEY,
                Employee_ID INT,
                Log_Date DATE NOT NULL,
                Check_In_Time TIME,
                Check_Out_Time TIME,
                Status VARCHAR(50) NOT NULL,
                FOREIGN KEY (Employee_ID)
                    REFERENCES UserAndAuth(Employee_ID)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS LeaveRequests (
                Request_ID INT AUTO_INCREMENT PRIMARY KEY,
                Employee_ID INT,
                Leave_Type VARCHAR(50) NOT NULL,
                Start_Date DATE NOT NULL,
                End_Date DATE NOT NULL,
                Remarks TEXT,
                Status VARCHAR(50) DEFAULT 'Pending',
                FOREIGN KEY (Employee_ID)
                    REFERENCES UserAndAuth(Employee_ID)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS Payroll (
                Payroll_ID INT AUTO_INCREMENT PRIMARY KEY,
                Employee_ID INT,
                Base_Salary DECIMAL(10, 2) NOT NULL,
                Allowances DECIMAL(10, 2) DEFAULT 0.00,
                Deductions DECIMAL(10, 2) DEFAULT 0.00,
                Net_Pay DECIMAL(10, 2) NOT NULL,
                Pay_Period VARCHAR(50) NOT NULL,
                FOREIGN KEY (Employee_ID)
                    REFERENCES UserAndAuth(Employee_ID)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()
        print("All database tables created successfully!")

    except mysql.connector.Error as err:
        if connection:
            connection.rollback()
        print(f"Database table creation failed: {err}")
        raise

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    create_tables()
