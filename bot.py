import os
import json
import requests
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ.get("TG_TOKEN")
PORT = int(os.environ.get("PORT", 8080))

def send_message(chat_id, text, reply_markup=None):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
    if reply_markup:
        payload["reply_markup"] = json.dumps(reply_markup)
    requests.post(url, json=payload)

def answer_callback(callback_id, text, url=None):
    api_url = f"https://api.telegram.org/bot{TOKEN}/answerCallbackQuery"
    payload = {"callback_query_id": callback_id, "text": text}
    if url:
        payload["url"] = url
    requests.post(api_url, json=payload)

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(length)
        update = json.loads(body)
        
        # 1. Создание карточки (Инлайн-режим)
        if "inline_query" in update:
            query = update["inline_query"]["query"].strip().split(" ")
            qid = update["inline_query"]["id"]
            
            price = query[0] if len(query) > 0 else "500"
            currency = query[1].lower() if len(query) > 1 else "stars"
            link = query[2] if len(query) > 2 else "t.me/nft/LuckyLocket-22890"
            
            # Если ссылка пришла без https://, добавляем для кнопки
            full_link = link if link.startswith("http") else f"https://{link}"
            
            # Берем название подарка из конца ссылки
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
                        [{"text": "Показать подарок", "url": full_link}], # ВЕРНУЛИ КНОПКУ
                        [
                            {"text": "Отклонить", "callback_data": "reject"},
                            {"text": "Принять", "callback_data": "accept"}
                        ]
                    ]
                }
            }
            
            requests.post(f"https://api.telegram.org/bot{TOKEN}/answerInlineQuery", 
                          json={"inline_query_id": qid, "results": [result], "cache_time": 0})
        
        # 2. Обработка нажатий на кнопки
        if "callback_query" in update:
            cb = update["callback_query"]
            
            if cb["data"] == "accept":
                # Отвечаем на клик всплывающим окном
                answer_callback(cb["id"], "Оффер принят! Переход в профиль...")
                
                # Отправляем сообщение с кнопкой на профиль
                send_message(cb["message"]["chat"]["id"], 
                             "✅ *Оффер принят!*\n\nПерейдите в профиль для завершения сделки:", 
                             {"inline_keyboard": [[{"text": "Перейти в профиль", "url": "https://t.me/okakokakokak20262026"}]]})
            else:
                # Если отклонил
                answer_callback(cb["id"], "Вы отклонили предложение.")
                             
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running")

if __name__ == "__main__":
    HTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
