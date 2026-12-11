
import os
from functools import wraps

from flask import Flask, request, jsonify, session
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash

import sqlfunc
import datafetch

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024

app.secret_key = os.getenv("SECRET_KEY")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=os.getenv("VERCEL") == "1",
    SESSION_COOKIE_SAMESITE="Lax",
)

CORS(app, supports_credentials=True)


def db_settings():
    return {
        "host": os.getenv("MYSQL_HOST"),
        "user": os.getenv("MYSQL_USER"),
        "password": os.getenv("MYSQL_PASSWORD"),
        "database": os.getenv("MYSQL_DATABASE", "dayflow_hrms"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
    }


def db_ready():
    settings = db_settings()
    return all(settings[key] for key in (
        "host", "user", "password", "database"
    ))


def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("employee_id"):
            return jsonify({"status": "error", "message": "Login required"}), 401
        return function(*args, **kwargs)
    return wrapper


def hr_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("employee_id"):
            return jsonify({"status": "error", "message": "Login required"}), 401

        if str(session.get("user_role", "")).lower() not in ("hr", "admin"):
            return jsonify({"status": "error", "message": "Access denied"}), 403

        return function(*args, **kwargs)
    return wrapper


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "database_configured": db_ready(),
        "secret_key_configured": bool(app.secret_key)
    })


@app.post("/api/signup")
def signup():
    data = request.get_json(silent=True) or {}

    employee_id = data.get("Employee_ID")
    email = (data.get("Email") or "").strip().lower()
    password = data.get("password") or ""

    if not employee_id or not email or len(password) < 8:
        return jsonify({
            "status": "error",
            "message": "Employee ID, email and password of at least 8 characters are required."
        }), 400

    if not db_ready():
        return jsonify({"status": "error", "message": "Database not configured"}), 503

    try:
        sqlfunc.insertdata(
            **db_settings(),
            table_name="UserAndAuth",
            data_dict={
                "Employee_ID": int(employee_id),
                "Email": email,
                "UserRole": "Employee",
                "password_hash": generate_password_hash(password),
                "email_ver": False
            }
        )

        return jsonify({
            "status": "success",
            "message": "Account created successfully."
        }), 201

    except Exception:
        app.logger.exception("Signup failed")
        return jsonify({
            "status": "error",
            "message": "Account could not be created. Check employee ID and email."
        }), 400


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get("Email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"status": "error", "message": "Email and password are required"}), 400

    if not db_ready():
        return jsonify({"status": "error", "message": "Database not configured"}), 503

    user_data = datafetch.verify_login(email)

    if not user_data:
        return jsonify({"status": "error", "message": "Invalid email or password"}), 401

    stored_hash = user_data.get("password_hash") or ""

    try:
        valid = check_password_hash(stored_hash, password)
    except (ValueError, TypeError):
        valid = False

    if not valid:
        return jsonify({"status": "error", "message": "Invalid email or password"}), 401

    session.clear()
    session["employee_id"] = user_data.get("Employee_ID")
    session["user_role"] = user_data.get("UserRole", "Employee")

    user_data.pop("password_hash", None)

    return jsonify({"status": "success", "data": user_data})


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"status": "success", "message": "Logged out"})


@app.get("/api/profile/<employee_id>")
@login_required
def get_profile(employee_id):
    if str(session["employee_id"]) != str(employee_id):
        return jsonify({"status": "error", "message": "Access denied"}), 403

    profile = datafetch.get_employee_profile(employee_id)

    if profile:
        return jsonify({"status": "success", "data": profile})

    return jsonify({"status": "error", "message": "Profile not found"}), 404


@app.get("/api/attendance/<employee_id>")
@login_required
def get_attendance(employee_id):
    if str(session["employee_id"]) != str(employee_id):
        return jsonify({"status": "error", "message": "Access denied"}), 403

    return jsonify({
        "status": "success",
        "data": datafetch.get_employee_attendance(employee_id)
    })


@app.get("/api/leave/history/<employee_id>")
@login_required
def get_leave_history(employee_id):
    if str(session["employee_id"]) != str(employee_id):
        return jsonify({"status": "error", "message": "Access denied"}), 403

    return jsonify({
        "status": "success",
        "data": datafetch.get_employee_leave_history(employee_id)
    })


@app.post("/api/insert/LeaveRequests")
@login_required
def submit_leave():
    data = request.get_json(silent=True) or {}

    try:
        employee_id = int(data.get("Employee_ID"))
    except (TypeError, ValueError):
        return jsonify({"status": "error", "message": "Invalid employee ID"}), 400

    if str(employee_id) != str(session["employee_id"]):
        return jsonify({"status": "error", "message": "Access denied"}), 403

    leave_type = data.get("Leave_Type")
    start_date = data.get("Start_Date")
    end_date = data.get("End_Date")
    remarks = (data.get("Remarks") or "").strip()

    if not all([leave_type, start_date, end_date, remarks]):
        return jsonify({"status": "error", "message": "All leave fields are required"}), 400

    if leave_type not in ("Paid Leave", "Sick Leave"):
        return jsonify({"status": "error", "message": "Invalid leave type"}), 400

    if end_date < start_date:
        return jsonify({"status": "error", "message": "Invalid date range"}), 400

    try:
        sqlfunc.insertdata(
            **db_settings(),
            table_name="LeaveRequests",
            data_dict={
                "Employee_ID": employee_id,
                "Leave_Type": leave_type,
                "Start_Date": start_date,
                "End_Date": end_date,
                "Remarks": remarks,
                "Status": "Pending"
            }
        )

        return jsonify({"status": "success", "message": "Leave request submitted"}), 201

    except Exception:
        app.logger.exception("Leave submission failed")
        return jsonify({"status": "error", "message": "Could not submit leave request"}), 400


@app.get("/api/admin/attendance/today")
@hr_required
def get_global_attendance():
    return jsonify({
        "status": "success",
        "data": datafetch.get_todays_global_attendance()
    })


@app.get("/api/admin/leave/pending")
@hr_required
def get_pending_leaves():
    return jsonify({
        "status": "success",
        "data": datafetch.get_pending_leave_approvals()
    })


@app.get("/api/admin/dashboard")
@hr_required
def admin_dashboard_metrics():
    headcount = datafetch.get_total_employee_count()
    on_leave = datafetch.get_active_on_leave_count()

    return jsonify({
        "status": "success",
        "data": {
            "total_employees": headcount["total_employees"],
            "on_leave_today": on_leave["on_leave_today"]
        }
    })


@app.get("/api/admin/employees")
@hr_required
def admin_get_employees():
    return jsonify({
        "status": "success",
        "data": datafetch.get_all_employees()
    })


@app.get("/api/admin/payroll")
@hr_required
def admin_get_payroll():
    return jsonify({
        "status": "success",
        "data": datafetch.get_all_payroll()
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        debug=False,
        port=int(os.getenv("PORT", "5000"))
    )
