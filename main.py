from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os
import time
import hashlib

app = Flask(__name__, static_folder='.')
CORS(app)

# 数据库初始化
def init_db():
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS players (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        gold REAL DEFAULT 0,
        click_power REAL DEFAULT 1,
        auto_income REAL DEFAULT 0,
        level INTEGER DEFAULT 1,
        total_earned REAL DEFAULT 0,
        last_logout REAL DEFAULT 0
    )''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({"error": "用户名和密码不能为空"}), 400
    
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    
    existing = c.execute("SELECT id FROM players WHERE username=?", (username,)).fetchone()
    if existing:
        conn.close()
        return jsonify({"error": "用户名已存在"}), 400
    
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    c.execute("INSERT INTO players (username, password) VALUES (?, ?)", (username, pw_hash))
    conn.commit()
    conn.close()
    
    return jsonify({"message": "注册成功"}), 201

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    player = c.execute("SELECT * FROM players WHERE username=? AND password=?", 
                       (username, pw_hash)).fetchone()
    
    if not player:
        conn.close()
        return jsonify({"error": "用户名或密码错误"}), 401
    
    # 计算离线收益
    current_time = time.time()
    offline_seconds = current_time - player[7] if player[7] > 0 else 0
    offline_earn = player[4] * offline_seconds  # auto_income * 秒数
    new_gold = player[3] + offline_earn
    
    # 更新最后登录时间
    c.execute("UPDATE players SET last_logout=? WHERE id=?", (current_time, player[0]))
    conn.commit()
    conn.close()
    
    return jsonify({
        "id": player[0],
        "username": player[1],
        "gold": new_gold,
        "click_power": player[4],
        "auto_income": player[5],
        "level": player[6],
        "total_earned": player[7],
        "offline_earn": offline_earn
    }), 200

@app.route('/save', methods=['POST'])
def save():
    data = request.get_json()
    username = data.get('username')
    
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    
    current_time = time.time()
    c.execute("""UPDATE players SET 
        gold=?, click_power=?, auto_income=?, level=?, 
        total_earned=?, last_logout=?
        WHERE username=?""", (
        data.get('gold', 0),
        data.get('click_power', 1),
        data.get('auto_income', 0),
        data.get('level', 1),
        data.get('total_earned', 0),
        current_time,
        username
    ))
    conn.commit()
    conn.close()
    
    return jsonify({"message": "保存成功"}), 200

@app.route('/rank', methods=['GET'])
def rank():
    conn = sqlite3.connect('game.db')
    c = conn.cursor()
    players = c.execute(
        "SELECT username, level, total_earned, gold FROM players ORDER BY total_earned DESC LIMIT 50"
    ).fetchall()
    conn.close()
    
    rank_list = [{
        "username": p[0],
        "level": p[1],
        "total_earned": p[2],
        "gold": p[3]
    } for p in players]
    
    return jsonify(rank_list), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)