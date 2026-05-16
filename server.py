#!/usr/bin/env python3
import json
import os
import sqlite3
import threading
from datetime import datetime, timedelta
from http.server import HTTPServer, SimpleHTTPRequestHandler

DB_PATH = 'club.db'
db_lock = threading.Lock()


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db_lock:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT UNIQUE NOT NULL,
                level TEXT NOT NULL DEFAULT '普通',
                points INTEGER DEFAULT 0,
                balance INTEGER DEFAULT 0,
                expiry_date TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS points_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL,
                type TEXT NOT NULL,
                amount INTEGER NOT NULL,
                description TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (member_id) REFERENCES members(id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tables (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_number TEXT UNIQUE NOT NULL,
                table_type TEXT NOT NULL DEFAULT '普通台',
                status TEXT NOT NULL DEFAULT '空闲',
                rate INTEGER NOT NULL DEFAULT 20
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_id INTEGER NOT NULL,
                member_id INTEGER,
                start_time TEXT NOT NULL,
                end_time TEXT,
                total_cost INTEGER DEFAULT 0,
                points_used INTEGER DEFAULT 0,
                status TEXT DEFAULT '进行中',
                FOREIGN KEY (table_id) REFERENCES tables(id),
                FOREIGN KEY (member_id) REFERENCES members(id)
            )
        ''')

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_id INTEGER NOT NULL,
                member_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                status TEXT DEFAULT '待生效',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (table_id) REFERENCES tables(id),
                FOREIGN KEY (member_id) REFERENCES members(id)
            )
        ''')

        cursor.execute('SELECT COUNT(*) FROM tables')
        if cursor.fetchone()[0] == 0:
            tables_data = [
                ('A01', '普通台', '空闲', 20),
                ('A02', '普通台', '空闲', 20),
                ('A03', '普通台', '空闲', 20),
                ('A04', '普通台', '空闲', 20),
                ('B01', '贵宾台', '空闲', 50),
                ('B02', '贵宾台', '空闲', 50),
                ('B03', '贵宾台', '空闲', 50),
            ]
            cursor.executemany('INSERT INTO tables (table_number, table_type, status, rate) VALUES (?, ?, ?, ?)', tables_data)

        conn.commit()
        conn.close()


def calculate_cost(table_rate, start_time, end_time):
    start = datetime.fromisoformat(start_time)
    end = datetime.fromisoformat(end_time)
    
    if (end - start).total_seconds() < 60:
        return 0

    def get_segment_boundaries(dt):
        day_start = dt.replace(hour=0, minute=0, second=0, microsecond=0)
        peak_start = dt.replace(hour=18, minute=0, second=0, microsecond=0)
        peak_end = dt.replace(hour=22, minute=0, second=0, microsecond=0)
        next_day = day_start + timedelta(days=1)
        return [day_start, peak_start, peak_end, next_day]

    total_cost = 0
    current = start

    while current < end:
        boundaries = get_segment_boundaries(current)
        next_boundary = None
        for b in boundaries:
            if b > current:
                next_boundary = b
                break
        
        segment_end = min(next_boundary, end)
        minutes_in_segment = int((segment_end - current).total_seconds() / 60)
        
        if minutes_in_segment > 0:
            hour = current.hour
            rate = table_rate
            if 18 <= hour < 22:
                rate = int(rate * 1.5)
            total_cost += minutes_in_segment * rate
        
        current = segment_end

    return total_cost


class ClubHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory='.', **kwargs)

    def do_GET(self):
        if self.path.startswith('/api/'):
            self.handle_api_get()
        else:
            super().do_GET()

    def do_POST(self):
        if self.path.startswith('/api/'):
            self.handle_api_post()
        else:
            self.send_error(405, 'Method Not Allowed')

    def do_PUT(self):
        if self.path.startswith('/api/'):
            self.handle_api_put()
        else:
            self.send_error(405, 'Method Not Allowed')

    def do_DELETE(self):
        if self.path.startswith('/api/'):
            self.handle_api_delete()
        else:
            self.send_error(405, 'Method Not Allowed')

    def send_json_response(self, data, status_code=200):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def get_json_body(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)
        return json.loads(body.decode('utf-8'))

    def handle_api_get(self):
        path = self.path[5:]

        if path == 'members':
            with db_lock:
                conn = get_db_connection()
                members = conn.execute('SELECT * FROM members ORDER BY created_at DESC').fetchall()
                conn.close()
                self.send_json_response([dict(m) for m in members])

        elif path.startswith('members/'):
            member_id = path.split('/')[1]
            with db_lock:
                conn = get_db_connection()
                member = conn.execute('SELECT * FROM members WHERE id = ?', (member_id,)).fetchone()
                history = conn.execute('SELECT * FROM points_history WHERE member_id = ? ORDER BY created_at DESC', (member_id,)).fetchall()
                conn.close()
                if member:
                    self.send_json_response({'member': dict(member), 'history': [dict(h) for h in history]})
                else:
                    self.send_json_response({'error': '会员不存在'}, 404)

        elif path == 'tables':
            with db_lock:
                conn = get_db_connection()
                tables = conn.execute('SELECT * FROM tables ORDER BY table_number').fetchall()
                conn.close()
                self.send_json_response([dict(t) for t in tables])

        elif path == 'sessions':
            with db_lock:
                conn = get_db_connection()
                sessions = conn.execute('''
                    SELECT s.*, t.table_number, m.name as member_name
                    FROM sessions s
                    JOIN tables t ON s.table_id = t.id
                    LEFT JOIN members m ON s.member_id = m.id
                    ORDER BY s.start_time DESC
                ''').fetchall()
                conn.close()
                self.send_json_response([dict(s) for s in sessions])

        elif path == 'reservations':
            with db_lock:
                conn = get_db_connection()
                reservations = conn.execute('''
                    SELECT r.*, t.table_number, m.name as member_name
                    FROM reservations r
                    JOIN tables t ON r.table_id = t.id
                    JOIN members m ON r.member_id = m.id
                    ORDER BY r.date DESC, r.start_time DESC
                ''').fetchall()
                conn.close()
                self.send_json_response([dict(r) for r in reservations])

        elif path.startswith('statistics/'):
            date = path.split('/')[1]
            with db_lock:
                conn = get_db_connection()
                revenue = conn.execute('''
                    SELECT SUM(total_cost) as total
                    FROM sessions
                    WHERE DATE(start_time) = ? AND status = '已结束'
                ''', (date,)).fetchone()

                usage = conn.execute('''
                    SELECT t.id, t.table_number,
                           COUNT(s.id) as session_count,
                           SUM(STRFTIME('%s', s.end_time) - STRFTIME('%s', s.start_time)) / 60 as total_minutes
                    FROM tables t
                    LEFT JOIN sessions s ON t.id = s.table_id AND DATE(s.start_time) = ? AND s.status = '已结束'
                    GROUP BY t.id
                ''', (date,)).fetchall()

                ranking = conn.execute('''
                    SELECT m.id, m.name, SUM(s.total_cost) as total_spent
                    FROM members m
                    JOIN sessions s ON m.id = s.member_id
                    WHERE DATE(s.start_time) = ? AND s.status = '已结束'
                    GROUP BY m.id
                    ORDER BY total_spent DESC
                    LIMIT 10
                ''', (date,)).fetchall()
                conn.close()

                self.send_json_response({
                    'daily_revenue': revenue['total'] or 0,
                    'table_usage': [dict(u) for u in usage],
                    'member_ranking': [dict(r) for r in ranking]
                })

        else:
            self.send_json_response({'error': 'Not Found'}, 404)

    def handle_api_post(self):
        path = self.path[5:]
        data = self.get_json_body()

        if path == 'members':
            try:
                with db_lock:
                    conn = get_db_connection()
                    cursor = conn.cursor()
                    cursor.execute('''
                        INSERT INTO members (name, phone, level, expiry_date)
                        VALUES (?, ?, ?, ?)
                    ''', (data['name'], data['phone'], data['level'], data.get('expiry_date')))
                    member_id = cursor.lastrowid
                    conn.commit()
                    conn.close()
                    self.send_json_response({'id': member_id, 'message': '会员注册成功'})
            except sqlite3.IntegrityError:
                self.send_json_response({'error': '该手机号已注册'}, 400)

        elif path == 'members/recharge':
            with db_lock:
                conn = get_db_connection()
                conn.execute('''
                    UPDATE members SET balance = balance + ? WHERE id = ?
                ''', (data['amount'], data['member_id']))
                conn.execute('''
                    INSERT INTO points_history (member_id, type, amount, description)
                    VALUES (?, '充值', ?, '余额充值')
                ''', (data['member_id'], data['amount']))
                conn.commit()
                conn.close()
                self.send_json_response({'message': '充值成功'})

        elif path == 'sessions/start':
            with db_lock:
                conn = get_db_connection()
                table = conn.execute('SELECT * FROM tables WHERE id = ?', (data['table_id'],)).fetchone()
                if not table:
                    conn.close()
                    self.send_json_response({'error': '桌台不存在'}, 404)
                    return
                if table['status'] != '空闲':
                    conn.close()
                    self.send_json_response({'error': '桌台不可用'}, 400)
                    return

                start_time = datetime.now().isoformat()
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO sessions (table_id, member_id, start_time)
                    VALUES (?, ?, ?)
                ''', (data['table_id'], data.get('member_id'), start_time))
                conn.execute('UPDATE tables SET status = ? WHERE id = ?', ('使用中', data['table_id']))
                conn.commit()
                session_id = cursor.lastrowid
                conn.close()
                self.send_json_response({'id': session_id, 'message': '开台成功'})

        elif path == 'sessions/end':
            with db_lock:
                conn = get_db_connection()
                session = conn.execute('SELECT * FROM sessions WHERE id = ?', (data['session_id'],)).fetchone()
                if not session or session['status'] != '进行中':
                    conn.close()
                    self.send_json_response({'error': '无效的会话'}, 404)
                    return

                table = conn.execute('SELECT * FROM tables WHERE id = ?', (session['table_id'],)).fetchone()
                end_time = datetime.now().isoformat()
                total_cost = calculate_cost(table['rate'], session['start_time'], end_time)
                points_used = 0
                points_earned = total_cost // 10

                try:
                    conn.execute('BEGIN TRANSACTION')

                    if session['member_id']:
                        member = conn.execute('SELECT * FROM members WHERE id = ?', (session['member_id'],)).fetchone()
                        
                        if data.get('use_points', False) and member['points'] > 0:
                            points_value = member['points'] // 100
                            if points_value >= total_cost:
                                points_used = total_cost * 100
                                total_cost = 0
                            else:
                                points_used = member['points']
                                total_cost -= points_value
                        
                        if member['balance'] < total_cost:
                            conn.execute('ROLLBACK')
                            conn.close()
                            self.send_json_response({'error': '余额不足，请先充值'}, 400)
                            return
                        
                        conn.execute('''
                            UPDATE members SET balance = balance - ?, points = points - ? + ?
                            WHERE id = ?
                        ''', (total_cost, points_used, points_earned, session['member_id']))

                        conn.execute('''
                            INSERT INTO points_history (member_id, type, amount, description)
                            VALUES (?, '消费', ?, '消费获得积分')
                        ''', (session['member_id'], points_earned))
                    
                    conn.execute('''
                        UPDATE sessions
                        SET end_time = ?, total_cost = ?, points_used = ?, status = '已结束'
                        WHERE id = ?
                    ''', (end_time, total_cost, points_used, data['session_id']))

                    conn.execute('UPDATE tables SET status = ? WHERE id = ?', ('空闲', session['table_id']))
                    
                    conn.execute('COMMIT')
                    conn.close()
                    self.send_json_response({'message': '结台成功', 'total_cost': total_cost, 'points_used': points_used})
                    
                except Exception as e:
                    conn.execute('ROLLBACK')
                    conn.close()
                    self.send_json_response({'error': f'结台失败: {str(e)}'}, 500)

        elif path == 'reservations':
            with db_lock:
                conn = get_db_connection()
                conflict = conn.execute('''
                    SELECT * FROM reservations
                    WHERE table_id = ? AND date = ? AND status = '待生效'
                    AND ((start_time <= ? AND end_time > ?) OR (start_time < ? AND end_time >= ?))
                ''', (data['table_id'], data['date'], data['start_time'], data['start_time'], data['end_time'], data['end_time'])).fetchone()
                if conflict:
                    conn.close()
                    self.send_json_response({'error': '该时间段已被预约'}, 400)
                    return

                conn.execute('''
                    INSERT INTO reservations (table_id, member_id, date, start_time, end_time)
                    VALUES (?, ?, ?, ?, ?)
                ''', (data['table_id'], data['member_id'], data['date'], data['start_time'], data['end_time']))
                conn.commit()
                conn.close()
                self.send_json_response({'message': '预约成功'})

        else:
            self.send_json_response({'error': 'Not Found'}, 404)

    def handle_api_put(self):
        path = self.path[5:]
        data = self.get_json_body()

        if path.startswith('tables/'):
            table_id = path.split('/')[1]
            with db_lock:
                conn = get_db_connection()
                conn.execute('UPDATE tables SET status = ? WHERE id = ?', (data['status'], table_id))
                conn.commit()
                conn.close()
                self.send_json_response({'message': '状态更新成功'})

        else:
            self.send_json_response({'error': 'Not Found'}, 404)

    def handle_api_delete(self):
        path = self.path[5:]

        if path.startswith('reservations/'):
            reservation_id = path.split('/')[1]
            with db_lock:
                conn = get_db_connection()
                conn.execute('DELETE FROM reservations WHERE id = ?', (reservation_id,))
                conn.commit()
                conn.close()
                self.send_json_response({'message': '取消预约成功'})

        else:
            self.send_json_response({'error': 'Not Found'}, 404)

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()


def check_reservations():
    while True:
        now = datetime.now()
        current_date = now.strftime('%Y-%m-%d')
        current_time = now.strftime('%H:%M')

        with db_lock:
            conn = get_db_connection()
            reservations = conn.execute('''
                SELECT * FROM reservations
                WHERE date = ? AND start_time = ? AND status = '待生效'
            ''', (current_date, current_time)).fetchall()

            for res in reservations:
                table = conn.execute('SELECT * FROM tables WHERE id = ?', (res['table_id'],)).fetchone()
                if table and table['status'] == '空闲':
                    start_time = datetime.now().isoformat()
                    conn.execute('''
                        INSERT INTO sessions (table_id, member_id, start_time)
                        VALUES (?, ?, ?)
                    ''', (res['table_id'], res['member_id'], start_time))
                    conn.execute('UPDATE tables SET status = ? WHERE id = ?', ('使用中', res['table_id']))
                    conn.execute('UPDATE reservations SET status = ? WHERE id = ?', ('已生效', res['id']))

            conn.commit()
            conn.close()

        threading.Event().wait(60)


if __name__ == '__main__':
    init_db()
    print('数据库初始化完成')

    reservation_thread = threading.Thread(target=check_reservations, daemon=True)
    reservation_thread.start()
    print('预约监控线程已启动')

    server = HTTPServer(('0.0.0.0', 8080), ClubHandler)
    print('服务器启动成功，访问 http://localhost:8080')
    server.serve_forever()
