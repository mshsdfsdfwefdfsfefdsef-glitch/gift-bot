import os
import json
import requests
from http.server import BaseHTTPRequestHandler, HTTPServer
import threading

TOKEN = os.environ.get("TG_TOKEN")
PORT = int(os.environ.get("PORT", 8080))
PROFILE_URL = "https://t.me/okakokakokak20262026"

def send_message(chat_id, text, reply_markup=None):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    requests.post(url, json=payload)

def answer_callback(callback_id, text):
    url = f"https://api.telegram.org/bot{TOKEN}/answerCallbackQuery"
    requests.post(url, json={"callback_query_id": callback_id, "text": text})

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length)
        update = json.loads(body)
        
        # Отправляем 200 OK сразу, чтобы Телеграм не ждал и не выдавал таймаут
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

        # Всю логику делаем в фоновом потоке, чтобы не тормозить сервер
        threading.Thread(target=self.process_update, args=(update,)).start()

    def process_update(self, update):
        try:
            # 1. Инлайн-запрос (создание карточки)
            if "inline_query" in update:
                query = update["inline_query"]["query"].strip().split(" ")
                qid = update["inline_query"]["id"]
                
                price = query[0] if len(query) > 0 else "500"
                currency = query[1].lower() if len(query) > 1 else "stars"
                link = query[2] if len(query) > 2 else "t.me/nft/LuckyLocket-22890"
                
                full_link = link if link.startswith("http") else f"https://{link}"
                name = link.split('/')[-1].replace('-', ' ')
                curr_text = "💎" if "gram" in currency else "⭐️"
                
                result = {
                    "type": "article",
                    "id": str(os.urandom(4).hex()),
                    "title": f"Кинуть оффер за {price}",
                    "input_message_content": {
                        "message_text": f"Предложение о покупке этого подарка за {price} {curr_text}\n\nДействует 1 час\n\nПодарок: {name}"
                    },
                    "reply_markup": {
                        "inline_keyboard": [
                            [{"text": "Показать подарок", "url": full_link}],
                            [
                                {"text": "Отклонить", "callback_data": "reject"},
                                {"text": "Принять", "callback_data": "accept"}
                            ]
                        ]
                    }
                }
                
                requests.post(f"https://api.telegram.org/bot{TOKEN}/answerInlineQuery", 
                              json={"inline_query_id": qid, "results": [result], "cache_time": 0})
            
            # 2. Обработка кнопок
            if "callback_query" in update:
                cb = update["callback_query"]
                chat_id = cb["message"]["chat"]["id"]
                
                if cb["data"] == "accept":
                    answer_callback(cb["id"], "Принято!")
                    send_message(chat_id, 
                                 "✅ *Оффер принят!*\n\nПерейдите в профиль для завершения сделки:", 
                                 {"inline_keyboard": [[{"text": "Перейти в профиль", "url": PROFILE_URL}]]})
                else:
                    answer_callback(cb["id"], "Вы отклонили предложение.")
        except Exception as e:
            print(f"Error: {e}")

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")

if __name__ == "__main__":
    HTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
