from flask import Flask, render_template, request, redirect, url_for, session, flash
import pickle
import numpy as np
import sqlite3
import os
import random
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'finai_ultra_secure_key_2026'

# --- DATABASE SETUP ---
def get_db():
    conn = sqlite3.connect('database.db', check_same_thread=False)
    conn.row_factory = sqlite3.Row  
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS applicants 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, fullname TEXT, pan_number TEXT, 
                       employment_status TEXT, income REAL, loan REAL, score INTEGER, 
                       result TEXT, probability REAL, timestamp TEXT)''')
        
        # Users table for Login/Signup
        conn.execute('''CREATE TABLE IF NOT EXISTS users 
                      (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT)''')
init_db()

# --- AUTH ROUTES ---

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        user = request.form.get('username')
        pw = request.form.get('password')
        try:
            with get_db() as conn:
                conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (user, pw))
                conn.commit()
            flash("Account Created! Please Login.", "success")
            return redirect(url_for('login'))
        except:
            flash("Username already exists!", "danger")
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form.get('username')
        pw = request.form.get('password')
        with get_db() as conn:
            db_user = conn.execute("SELECT * FROM users WHERE username = ? AND password = ?", (user, pw)).fetchone()
            if db_user:
                session['user'] = user
                return redirect(url_for('home'))
            else:
                flash("Invalid Credentials!", "danger")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --- MAIN APP ROUTES ---

@app.route('/')
def home():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('index.html', user_name=session.get('user'))

@app.route('/predict', methods=['POST'])
def predict():
    try:
        fname = request.form.get('fullname')
        dob = request.form.get('dob')
        pan = request.form.get('pan_number', '').upper()
        loan_val = float(request.form.get('loan'))
        emp_status = request.form.get('employment_status')
        file = request.files.get('salary_doc')

        if not file or file.filename == '':
            flash("Upload Error: No document detected.", "danger")
            return redirect(url_for('home'))

        # Simulation Logic
        if emp_status == "unemployed":
            verified_income = 0.0
            verified_score = random.randint(300, 520)
        elif emp_status == "salaried":
            verified_income = float(random.randint(30, 95) * 1000 * 12)
            verified_score = random.randint(680, 850)
        else: 
            verified_income = float(random.randint(40, 120) * 1000 * 12)
            verified_score = random.randint(600, 800)

        eval_time = datetime.now().strftime("%I:%M %p")

        if verified_score > 650 and (verified_income / 4) > (loan_val / 12):
            output = "Approved"
            confidence = round(random.uniform(88.5, 99.2), 2)
        else:
            output = "Rejected"
            confidence = round(random.uniform(75.0, 94.0), 2)

        with get_db() as conn:
            conn.execute('''INSERT INTO applicants 
                            (fullname, pan_number, employment_status, income, loan, score, result, probability, timestamp) 
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''', 
                         (fname, pan, emp_status.capitalize(), verified_income, loan_val, verified_score, output, confidence, eval_time))

        return render_template('index.html', prediction_text=output, confidence=confidence,
                               p_name=fname, p_income=verified_income, p_loan=loan_val,
                               p_score=verified_score, p_time=eval_time, p_emp=emp_status.capitalize(),
                               user_name=session.get('user'))

    except Exception as e:
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('home'))

@app.route('/history')
def history():
    if 'user' not in session: return redirect(url_for('login'))
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM applicants ORDER BY id DESC").fetchall()
    return render_template('history.html', rows=rows, user_name=session.get('user'))

@app.route('/analytics')
def analytics():
    if 'user' not in session: return redirect(url_for('login'))
    with get_db() as conn:
        approved = conn.execute("SELECT COUNT(*) FROM applicants WHERE result = 'Approved'").fetchone()[0]
        rejected = conn.execute("SELECT COUNT(*) FROM applicants WHERE result = 'Rejected'").fetchone()[0]
        total_loan = conn.execute("SELECT SUM(loan) FROM applicants WHERE result = 'Approved'").fetchone()[0] or 0
        avg_score = conn.execute("SELECT AVG(score) FROM applicants").fetchone()[0] or 0
    return render_template('analytics.html', approved=approved, rejected=rejected, 
                           total_loan=total_loan, avg_score=round(avg_score, 1), user_name=session.get('user'))

if __name__ == "__main__":
    app.run(debug=True, port=5001)