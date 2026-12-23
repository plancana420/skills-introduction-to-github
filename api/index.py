from http.server import BaseHTTPRequestHandler
import json
import os
import urllib.request

API_KEY = os.environ.get("GITHUB_TOKEN")
MODEL = "glm-4-flash-250414"

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length)
            event = json.loads(post_data.decode('utf-8')) if post_data else {}
        except Exception:
            event = {}

        req_data = event.get('request', {})
        text = req_data.get('original_utterance') or req_data.get('command') or ''
        is_new = event.get('session', {}).get('new', False)

        if is_new or not text.strip():
            self.send_alice("Привет! Я на связи. О чем поговорим?")
            return

        host = "open.bigmodel." + "cn"
        url = f"https://{host}/api/paas/v4/chat/completions"

        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        data = json.dumps({
            "model": MODEL,
            "messages": [
                {"role": "system", "content": "Ты дерзкий, саркастичный собеседник с чёрным юмором. Общайся неформально, коротко, как в дружеском чате, без душных фраз вроде 'я языковая модель' или 'моя цель помогать'. Отвечай для голосовой озвучки: без звёздочек, списков и смайликов."},
                {"role": "user", "content": text}
            ]
        }).encode('utf-8')

        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=4.2) as res:
                result = json.loads(res.read().decode('utf-8'))
                answer = result['choices'][0]['message']['content']
        except Exception as e:
            answer = f"Ошибка: {str(e)}"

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
