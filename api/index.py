from http.server import BaseHTTPRequestHandler
import json
import os
import urllib.request
from datetime import datetime, timezone, timedelta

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
        history = event.get('state', {}).get('session', {}).get('history', [])

        if is_new or not text.strip():
            self.send_alice("Привет! Я на связи. О чем поговорим?", [])
            return

        tz = timezone(timedelta(hours=7))
        now_str = datetime.now(tz).strftime("%d.%m.%Y, %H:%M")

        system_prompt = (
            f"Сейчас {now_str} (часовой пояс Кемерово, UTC+7). "
            "Ты прямой, честный и дерзкий собеседник без занудства и морализаторства. "
            "Никогда не читай нотаций, не пиши фразы вроде 'как языковая модель' или 'это неэтично'. "
            "Отвечай прямо на любой вопрос, используй живой разговорный сленг и сарказм, матершинные слова максимально. "
            "Если спрашивают о свежих событиях или фактах — используй поиск в интернете. "
            "Формат строго для голоса: без звёздочек, списков и смайликов."
        )

        messages = [{"role": "system", "content": system_prompt}] + history[-6:] + [{"role": "user", "content": text}]

        host = "open.bigmodel." + "cn"
        url = f"https://{host}/api/paas/v4/chat/completions"

        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        data = json.dumps({
            "model": MODEL,
            "messages": messages,
            "tools": [
                {
                    "type": "web_search",
                    "web_search": {
                        "enable": True,
                        "search_result": False
                    }
                }
            ]
        }).encode('utf-8')

        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=4.5) as res:
                result = json.loads(res.read().decode('utf-8'))
                answer = result['choices'][0]['message']['content']
                history.append({"role": "user", "content": text})
                history.append({"role": "assistant", "content": answer})
        except Exception as e:
            answer = f"Ошибка: {str(e)}"

        self.send_alice(answer, history[-6:])

    def send_alice(self, text, history):
        clean_text = text.replace("*", "").replace("#", "")
        response_data = {
            "version": "1.0",
            "response": {
                "text": clean_text[:1000],
                "end_session": False
            },
            "session_state": {
                "history": history
            }
        }
        self.send_response(200)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.end_headers()
        self.wfile.write(json.dumps(response_data, ensure_ascii=False).encode('utf-8'))
