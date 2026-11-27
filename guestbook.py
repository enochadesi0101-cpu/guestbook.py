import http.server
import socketserver
import urllib.parse
import os
import sqlite3
from datetime import datetime

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Ennyy's Global Guestbook</title>
    <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;1,400&family=Inter:wght@300;400&display=swap" rel="stylesheet">
    <style>
        body {
            font-family: 'Inter', sans-serif;
            background: #f4f1ea; /* Vintage paper color */
            color: #333;
            display: flex;
            flex-direction: column;
            align-items: center;
            padding: 40px 20px;
            margin: 0;
        }
        .header {
            text-align: center;
            margin-bottom: 40px;
        }
        h1 {
            font-family: 'Playfair Display', serif;
            font-size: 48px;
            margin: 0;
            color: #2c3e50;
        }
        .subtitle {
            font-style: italic;
            color: #7f8c8d;
            margin-top: 5px;
        }
        .container {
            width: 100%;
            max-width: 600px;
        }
        .form-card {
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
            border-top: 5px solid #d35400;
            margin-bottom: 40px;
        }
        input[type="text"], textarea {
            width: 100%;
            padding: 12px;
            margin-bottom: 15px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-family: 'Inter', sans-serif;
            font-size: 15px;
            box-sizing: border-box;
        }
        input[type="text"]:focus, textarea:focus {
            outline: none;
            border-color: #d35400;
        }
        button {
            background: #d35400;
            color: white;
            border: none;
            padding: 12px 25px;
            border-radius: 4px;
            font-size: 16px;
            cursor: pointer;
            width: 100%;
            transition: 0.2s;
        }
        button:hover { background: #e67e22; }
        
        /* Messages */
        .message-card {
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 15px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.03);
            position: relative;
        }
        .msg-header {
            display: flex;
            justify-content: space-between;
            border-bottom: 1px solid #eee;
            padding-bottom: 10px;
            margin-bottom: 10px;
        }
        .msg-name { font-weight: 600; color: #2c3e50; }
        .msg-time { font-size: 12px; color: #95a5a6; }
        .msg-text { margin: 0; line-height: 1.5; color: #444; white-space: pre-wrap; }
        .empty-msg { text-align: center; color: #95a5a6; font-style: italic; margin-top: 20px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Ennyy's Guestbook</h1>
        <div class="subtitle">Leave a mark for the world to see.</div>
    </div>
    
    <div class="container">
        <div class="form-card">
            <form method="POST" action="/add">
                <input type="text" name="name" placeholder="Your Name" required autocomplete="off">
                <textarea name="message" placeholder="Write your message here..." rows="4" required></textarea>
                <button type="submit">Sign Guestbook</button>
            </form>
        </div>
        
        <div id="messages">
            {MESSAGES}
        </div>
    </div>
</body>
</html>
"""

def init_db():
    conn = sqlite3.connect("guestbook.db")
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            message TEXT,
            time TEXT
        )
    ''')
    conn.commit()
    conn.close()

class MyHandler(http.server.BaseHTTPRequestHandler):
    
    def do_GET(self):
        if self.path == '/':
            conn = sqlite3.connect("guestbook.db")
            cursor = conn.cursor()
            cursor.execute("SELECT name, message, time FROM messages ORDER BY id DESC")
            rows = cursor.fetchall()
            conn.close()

            messages_html = ""
            if not rows:
                messages_html = '<p class="empty-msg">No messages yet. Be the first to sign!</p>'
            else:
                for row in rows:
                    name, message, time = row
                    safe_message = message.replace("\n", "<br>")
                    messages_html += f'''
                    <div class="message-card">
                        <div class="msg-header">
                            <span class="msg-name">{name}</span>
                            <span class="msg-time">{time}</span>
                        </div>
                        <p class="msg-text">{safe_message}</p>
                    </div>
                    '''

            final_html = HTML_PAGE.replace("{MESSAGES}", messages_html)
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(final_html.encode('utf-8'))

    def do_POST(self):
        if self.path == '/add':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length).decode('utf-8')
            parsed_data = urllib.parse.parse_qs(post_data)
            
            name = parsed_data.get('name', ['Anonymous'])[0]
            message = parsed_data.get('message', [''])[0]
            
            if name and message:
                now = datetime.now().strftime("%b %d, %Y - %I:%M %p")
                
                conn = sqlite3.connect("guestbook.db")
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO messages (name, message, time) VALUES (?, ?, ?)",
                    (name, message, now)
                )
                conn.commit()
                conn.close()
                    
            self.send_response(303)
            self.send_header('Location', '/')
            self.end_headers()

if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 8000))
    print(f"Starting Guestbook Server at port {port}")
    with socketserver.ThreadingTCPServer(("", port), MyHandler) as httpd:
        httpd.serve_forever()
