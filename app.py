#!/usr/bin/env python3
"""
TASK MANAGER REST API - Fixed Version
"""

import json
import sqlite3
import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse

DB_NAME = 'tasks.db'

def init_database():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            completed INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    print("✅ Database initialized")

def get_all_tasks():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM tasks ORDER BY created_at DESC')
    tasks = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return tasks

def create_task(title, description):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('INSERT INTO tasks (title, description) VALUES (?, ?)', (title, description))
    task_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return get_task_by_id(task_id)

def get_task_by_id(task_id):
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM tasks WHERE id = ?', (task_id,))
    task = cursor.fetchone()
    conn.close()
    return dict(task) if task else None

def update_task(task_id, completed=None):
    if completed is not None:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute('UPDATE tasks SET completed = ? WHERE id = ?', (1 if completed else 0, task_id))
        conn.commit()
        conn.close()
    return get_task_by_id(task_id)

def delete_task(task_id):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM tasks WHERE id = ?', (task_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted

class TaskAPIHandler(BaseHTTPRequestHandler):
    def _send_json(self, data, status=200):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str).encode())
    
    def _send_html(self, html):
        self.send_response(200)
        self.send_header('Content-Type', 'text/html')
        self.end_headers()
        self.wfile.write(html.encode())
    
    def do_GET(self):
        parsed = urlparse(self.path)
        
        if parsed.path == '/tasks':
            tasks = get_all_tasks()
            self._send_json({'success': True, 'tasks': tasks})
        
        elif parsed.path == '/' or parsed.path == '/index.html':
            # Dashboard HTML
            html = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Task Manager API</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
        }
        .card {
            background: white;
            border-radius: 20px;
            padding: 30px;
            margin-bottom: 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        h1 { color: #667eea; margin-bottom: 10px; }
        h3 { margin-bottom: 15px; color: #333; }
        input, textarea {
            width: 100%;
            padding: 10px;
            margin: 10px 0;
            border: 1px solid #ddd;
            border-radius: 8px;
            font-size: 14px;
        }
        button {
            background: #667eea;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
        }
        button:hover { background: #5a67d8; }
        .task {
            background: #f8f9fa;
            border-radius: 10px;
            padding: 15px;
            margin: 10px 0;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .task.completed { opacity: 0.6; text-decoration: line-through; }
        .task-title { font-weight: bold; }
        .delete-btn {
            background: #ff4757;
            padding: 5px 15px;
            font-size: 12px;
        }
        .complete-btn {
            background: #00b894;
            padding: 5px 15px;
            font-size: 12px;
            margin-right: 10px;
        }
        .status {
            margin-top: 10px;
            padding: 10px;
            border-radius: 8px;
            display: none;
        }
        .status.success { background: #d4edda; color: #155724; display: block; }
        .status.error { background: #f8d7da; color: #721c24; display: block; }
    </style>
</head>
<body>
    <div class="container">
        <div class="card">
            <h1>📝 Task Manager</h1>
            <p>REST API with SQLite Database</p>
        </div>
        
        <div class="card">
            <h3>➕ Add New Task</h3>
            <input type="text" id="title" placeholder="Task title">
            <textarea id="desc" rows="2" placeholder="Description (optional)"></textarea>
            <button onclick="createTask()">Create Task</button>
            <div id="status" class="status"></div>
        </div>
        
        <div class="card">
            <h3>📋 Your Tasks</h3>
            <div id="tasks">Loading...</div>
        </div>
    </div>
    
    <script>
        async function loadTasks() {
            try {
                const res = await fetch('/tasks');
                const data = await res.json();
                if (data.tasks.length === 0) {
                    document.getElementById('tasks').innerHTML = '<p style="text-align:center; color:#666;">No tasks yet. Create one above!</p>';
                    return;
                }
                document.getElementById('tasks').innerHTML = data.tasks.map(task => `
                    <div class="task ${task.completed ? 'completed' : ''}">
                        <div>
                            <div class="task-title">${escapeHtml(task.title)}</div>
                            <div style="font-size: 12px; color:#666;">${escapeHtml(task.description || 'No description')}</div>
                            <div style="font-size: 11px; color:#999;">ID: ${task.id}</div>
                        </div>
                        <div>
                            ${!task.completed ? `<button class="complete-btn" onclick="completeTask(${task.id})">✓ Complete</button>` : ''}
                            <button class="delete-btn" onclick="deleteTask(${task.id})">🗑 Delete</button>
                        </div>
                    </div>
                `).join('');
            } catch(e) {
                document.getElementById('tasks').innerHTML = '<p style="color:#ff4757;">Error loading tasks</p>';
            }
        }
        
        async function createTask() {
            const title = document.getElementById('title').value;
            const desc = document.getElementById('desc').value;
            if (!title.trim()) {
                showStatus('Please enter a title', 'error');
                return;
            }
            try {
                const res = await fetch('/tasks', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({title: title, description: desc})
                });
                if (res.ok) {
                    showStatus('Task created!', 'success');
                    document.getElementById('title').value = '';
                    document.getElementById('desc').value = '';
                    loadTasks();
                    setTimeout(() => {
                        document.getElementById('status').style.display = 'none';
                    }, 2000);
                }
            } catch(e) {
                showStatus('Error creating task', 'error');
            }
        }
        
        async function completeTask(id) {
            await fetch(`/tasks/${id}`, {
                method: 'PUT',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({completed: true})
            });
            loadTasks();
        }
        
        async function deleteTask(id) {
            if (confirm('Delete this task?')) {
                await fetch(`/tasks/${id}`, {method: 'DELETE'});
                loadTasks();
            }
        }
        
        function showStatus(msg, type) {
            const status = document.getElementById('status');
            status.textContent = msg;
            status.className = `status ${type}`;
            status.style.display = 'block';
        }
        
        function escapeHtml(text) {
            const div = document.createElement('div');
            div.textContent = text;
            return div.innerHTML;
        }
        
        loadTasks();
        setInterval(loadTasks, 3000);
    </script>
</body>
</html>'''
            self._send_html(html)
        else:
            self._send_json({'error': 'Not found'}, 404)
    
    def do_POST(self):
        if self.path == '/tasks':
            length = int(self.headers.get('Content-Length', 0))
            data = json.loads(self.rfile.read(length))
            task = create_task(data.get('title', ''), data.get('description', ''))
            self._send_json({'success': True, 'task': task}, 201)
        else:
            self._send_json({'error': 'Not found'}, 404)
    
    def do_PUT(self):
        if self.path.startswith('/tasks/'):
            task_id = int(self.path.split('/')[2])
            length = int(self.headers.get('Content-Length', 0))
            data = json.loads(self.rfile.read(length))
            task = update_task(task_id, data.get('completed'))
            self._send_json({'success': True, 'task': task})
        else:
            self._send_json({'error': 'Not found'}, 404)
    
    def do_DELETE(self):
        if self.path.startswith('/tasks/'):
            task_id = int(self.path.split('/')[2])
            deleted = delete_task(task_id)
            self._send_json({'success': deleted})
        else:
            self._send_json({'error': 'Not found'}, 404)
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def log_message(self, format, *args):
        pass

def run_server():
    init_database()
    port = 8080
    server = HTTPServer(('0.0.0.0', port), TaskAPIHandler)
    print(f"""
╔════════════════════════════════════════════╗
║     📝 TASK MANAGER REST API              ║
║     Python + SQLite                       ║
╚════════════════════════════════════════════╝

🌐 Server: http://localhost:{port}
📊 Dashboard: http://localhost:{port}/

Press Ctrl+C to stop
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")
    server.serve_forever()

if __name__ == "__main__":
    run_server()
