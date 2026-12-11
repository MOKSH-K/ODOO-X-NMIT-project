
import os
import mysql.connector


DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST"),
    "user": os.getenv("MYSQL_USER"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": os.getenv("MYSQL_DATABASE"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
}


def get_db_connection():
    try:
        required = ["host", "user", "password", "database"]

        if not all(DB_CONFIG.get(key) for key in required):
            print("Database environment variables are not configured.")
            return None

        return mysql.connector.connect(**DB_CONFIG)

    except mysql.connector.Error as err:
        print(f"Database connection error: {err}")
        return None


# 1. AUTHENTICATION

def verify_login(email):
    connection = get_db_connection()
    if not connection:
        return None

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT Employee_ID, Email, UserRole, password_hash
            FROM UserAndAuth
            WHERE Email = %s
        """

        cursor.execute(query, (email,))
        return cursor.fetchone()

    except mysql.connector.Error as err:
        print(f"Error verifying login: {err}")
        return None

    finally:
        if cursor:
            cursor.close()
        connection.close()


# 2. EMPLOYEE PROFILE

def get_employee_profile(employee_id):
    connection = get_db_connection()
    if not connection:
        return None

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT p.Employee_ID, p.Name, p.Department,
                   p.Designation, p.Phone_no, p.DOJ, u.Email
            FROM EMPprof p
            LEFT JOIN UserAndAuth u
                ON p.Employee_ID = u.Employee_ID
            WHERE p.Employee_ID = %s
        """

        cursor.execute(query, (employee_id,))
        return cursor.fetchone()

    except mysql.connector.Error as err:
        print(f"Error fetching profile: {err}")
        return None

    finally:
        if cursor:
            cursor.close()
        connection.close()


# 3. ATTENDANCE

def get_employee_attendance(employee_id):
    connection = get_db_connection()
    if not connection:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT Log_Date, Check_In_Time, Check_Out_Time, Status
            FROM AttendanceLogs
            WHERE Employee_ID = %s
            ORDER BY Log_Date DESC
        """

        cursor.execute(query, (employee_id,))
        return cursor.fetchall()

    except mysql.connector.Error as err:
        print(f"Error fetching attendance: {err}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_todays_global_attendance():
    connection = get_db_connection()
    if not connection:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT a.Employee_ID, p.Name, a.Check_In_Time,
                   a.Check_Out_Time, a.Status, a.Log_Date
            FROM AttendanceLogs a
            LEFT JOIN EMPprof p
                ON a.Employee_ID = p.Employee_ID
            WHERE a.Log_Date = CURDATE()
        """

        cursor.execute(query)
        return cursor.fetchall()

    except mysql.connector.Error as err:
        print(f"Error fetching global attendance: {err}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


# 4. LEAVE MANAGEMENT

def get_employee_leave_history(employee_id):
    connection = get_db_connection()
    if not connection:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT Leave_Type, Start_Date, End_Date, Remarks, Status
            FROM LeaveRequests
            WHERE Employee_ID = %s
        """

        cursor.execute(query, (employee_id,))
        return cursor.fetchall()

    except mysql.connector.Error as err:
        print(f"Error fetching leave history: {err}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_pending_leave_approvals():
    connection = get_db_connection()
    if not connection:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT l.Request_ID, l.Employee_ID, p.Name,
                   l.Leave_Type, l.Start_Date, l.End_Date,
                   l.Remarks, l.Status
            FROM LeaveRequests l
            LEFT JOIN EMPprof p
                ON l.Employee_ID = p.Employee_ID
            WHERE l.Status = 'Pending'
        """

        cursor.execute(query)
        return cursor.fetchall()

    except mysql.connector.Error as err:
        print(f"Error fetching pending leaves: {err}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


# 5. ADMIN DASHBOARD METRICS

def get_total_employee_count():
    connection = get_db_connection()
    if not connection:
        return {"total_employees": 0}

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)
        cursor.execute(
            "SELECT COUNT(*) AS total_employees FROM UserAndAuth"
        )
        return cursor.fetchone()

    except mysql.connector.Error as err:
        print(f"Error counting employees: {err}")
        return {"total_employees": 0}

    finally:
        if cursor:
            cursor.close()
        connection.close()


def get_active_on_leave_count():
    connection = get_db_connection()
    if not connection:
        return {"on_leave_today": 0}

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT COUNT(*) AS on_leave_today
            FROM LeaveRequests
            WHERE Status = 'Approved'
              AND CURDATE() BETWEEN Start_Date AND End_Date
        """

        cursor.execute(query)
        return cursor.fetchone()

    except mysql.connector.Error as err:
        print(f"Error counting active leaves: {err}")
        return {"on_leave_today": 0}

    finally:
        if cursor:
            cursor.close()
        connection.close()


# 6. ADMIN: EMPLOYEES AND PROFILES

def get_all_employees():
    connection = get_db_connection()
    if not connection:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT u.Employee_ID, u.Email, u.UserRole,
                   p.Name, p.Department, p.Designation, p.Phone_no
            FROM UserAndAuth u
            LEFT JOIN EMPprof p
                ON u.Employee_ID = p.Employee_ID
        """

        cursor.execute(query)
        return cursor.fetchall()

    except mysql.connector.Error as err:
        print(f"Error fetching employees: {err}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()


# 7. ADMIN: PAYROLL

def get_all_payroll():
    connection = get_db_connection()
    if not connection:
        return []

    cursor = None
    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT pay.Payroll_ID, pay.Employee_ID,
                   pay.Base_Salary, pay.Allowances,
                   pay.Deductions, pay.Net_Pay,
                   pay.Pay_Period, p.Name, p.Department
            FROM Payroll pay
            LEFT JOIN EMPprof p
                ON pay.Employee_ID = p.Employee_ID
        """

        cursor.execute(query)
        return cursor.fetchall()

    except mysql.connector.Error as err:
        print(f"Error fetching payroll: {err}")
        return []

    finally:
        if cursor:
            cursor.close()
        connection.close()
