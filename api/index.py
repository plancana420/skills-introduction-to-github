from http.server import BaseHTTPRequestHandler
import json
import os
import urllib.request

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN")
MODEL = "deepseek/DeepSeek-V3-0324"

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        event = json.loads(post_data.decode('utf-8'))

        text = event.get('request', {}).get('original_utterance', '')

        if not text or (event.get('session', {}).get('new', False) and text.lower() in ['запусти навык']):
            self.send_alice("Привет! Я DeepSeek. О чем поговорим?")
            return

        if not GITHUB_TOKEN:
            self.send_alice("Ошибка: токен GITHUB_TOKEN не найден в настройках Vercel.")
            return

        host = "models.github." + "ai"
        url = f"https://{host}/inference/chat/completions"

        headers = {
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        data = json.dumps({
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "Ты голосовой помощник на умной колонке. Отвечай кратко, по делу, без длинных списков, звездочек и сложных символов."},
                {"role": "user", "content": text}
            ]
        }).encode('utf-8')

        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=4.2) as res:
                raw_body = res.read().decode('utf-8')
                if not raw_body.strip():
                    answer = f"Пустой ответ от сервера. Статус: {res.status}"
                else:
                    result = json.loads(raw_body)
                    answer = result['choices'][0]['message']['content']
        except Exception as e:
            answer = f"Ошибка сервера: {str(e)}"

        self.send_alice(answer)

    def send_alice(self, text):
        clean_text = text.replace("*", "").replace("#", "")
        response_data = {
            "version": "1.0",
            "response": {
                "text": clean_text[:1000],
                "end_session": False
            }
        }
        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode('utf-8'))
