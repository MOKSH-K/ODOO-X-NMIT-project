
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash

import sqlfunc
import datafetch

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1 * 1024 * 1024

CORS(app)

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

@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "database_configured": db_ready()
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
        return jsonify({
            "status": "error",
            "message": "Database environment variables are not configured."
        }), 503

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
            "message": "Account could not be created. Check the employee ID and email."
        }), 400


@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get("Email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password are required."
        }), 400

    if not db_ready():
        return jsonify({
            "status": "error",
            "message": "Database is not configured."
        }), 503

    user_data = datafetch.verify_login(email)

    if not user_data:
        return jsonify({
            "status": "error",
            "message": "Invalid email or password."
        }), 401

    stored_hash = user_data.get("password_hash") or ""

    try:
        valid = check_password_hash(stored_hash, password)
    except (ValueError, TypeError):
        valid = False

    if not valid:
        return jsonify({
            "status": "error",
            "message": "Invalid email or password."
        }), 401

    user_data.pop("password_hash", None)

    return jsonify({
        "status": "success",
        "data": user_data
    })


@app.get("/api/profile/<employee_id>")
def get_profile(employee_id):
    profile = datafetch.get_employee_profile(employee_id)

    if profile:
        return jsonify({"status": "success", "data": profile})

    return jsonify({
        "status": "error",
        "message": "Profile not found"
    }), 404


@app.get("/api/attendance/<employee_id>")
def get_attendance(employee_id):
    return jsonify({
        "status": "success",
        "data": datafetch.get_employee_attendance(employee_id)
    })


@app.get("/api/admin/attendance/today")
def get_global_attendance():
    return jsonify({
        "status": "success",
        "data": datafetch.get_todays_global_attendance()
    })


@app.get("/api/leave/history/<employee_id>")
def get_leave_history(employee_id):
    return jsonify({
        "status": "success",
        "data": datafetch.get_employee_leave_history(employee_id)
    })


@app.get("/api/admin/leave/pending")
def get_pending_leaves():
    return jsonify({
        "status": "success",
        "data": datafetch.get_pending_leave_approvals()
    })


@app.get("/api/admin/dashboard")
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
def admin_get_employees():
    return jsonify({
        "status": "success",
        "data": datafetch.get_all_employees()
    })


@app.get("/api/admin/payroll")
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
