import sqlite3 
import telebot
import requests
import os
from config import TOKEN

TOKEN = "YOUR_TELEGRAM_TOKEN"

bot = telebot.TeleBot(TOKEN)

#=================PERSONALITY=============================

def load_personality():

    if not os.path.exists("personality.txt"):
        return "Ты Аврора, готический ИИ-собеседник."

    with open(
        "personality.txt",
        "r",
        encoding="utf-8"
        )as file:
          return file.read()

personality = load_personality()



#=======================MEMORY==============================
conn = sqlite3.connect("memory.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS messages(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    role TEXT,
    content TEXT
)"""
)
cursor.execute("""
CREATE TABLE IF NOT EXISTS memories (
   user_id INTEGER,
   fact TEXT
)"""
)

conn.commit()

#========================SAVE FUNC================================

def save_message(user_id, role, content):

    cursor.execute(
        "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
       (
       int(user_id),
        str(role),
        str(content)
        )
    )
    conn.commit()

#==========================SAVE MEMORY============================

def save_memory(user_id, fact):
   
    cursor.execute(
        "INSERT INTO memories (user_id, fact) VALUES (?, ?)",
        (
            int(user_id),
            str(fact)
            )
        )
    conn.commit()

#============================GET MEMORY===========================

def get_memories(user_id):

    cursor.execute(
        "SELECT fact FROM memories WHERE user_id = ?",
        (user_id,)
        )

    rows = cursor.fetchall()

    return "\n".join(
        row[0] for row in rows
        )

#===============================RESET===============================

@bot.message_handler(commands=["reset"])
def reset_memory(message):

    user_id = message.chat.id

    cursor.execute(
        "DELETE FROM messages WHERE user_id = ?",
        (user_id,)
        )

    cursor.execute(
        "DELETE FROM memories WHERE user_id = ?",
        (user_id,)
        )
    conn.commit()

    bot.send_message(
        user_id,
        "Я забыла всё, что знала о тебе."
        )

#==========================START==================================

@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "🖤Привет, я Аврора! Как твои дела?)")

#==================================LOAD LAST MESSAGES======================

def get_history(user_id):

    cursor.execute(
        """
        SELECT role, content
        FROM messages
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 10
        """,
        (user_id,)
        )

    rows = cursor.fetchall()

    rows.reverse()

    history = ""

    for role, content in rows:
        history += f"\n{role}:\n{content}\n"

    return history

#================================ОБРАБОТЧИК СООБЩЕНИЙ======================



@bot.message_handler(func=lambda message:True)
def chat(message):
    print("CHAT START")
    answer = ""
    memories = ""
    history = ""

    try:

        user_id = message.chat.id
        print("SAAVE MESSAGE")
        save_message(
            user_id,
            "Пользователь",
            str(message.text or "")
            )
      
        save_message(
            user_id,
            "ИИ",
           answer
            )
        print("GER MEMORY")
        memories = (get_memories(user_id))
        print ("GET HISTIRY")
        history = (get_history(user_id))

       

        prompt = f"""
           
            {personality}

            # ДОЛГОСРОЧНАЯ ПАМЯТЬ

             Известные факты о пользователе:
             {memories}
             
            # ИСТОРИЯ

            История разговора: 
             {history}

             Если пользователь сообщает важный факт о себе, запомни его.

            # НОВОЕ СООБЩЕНИЕ 

             Сообщение пользователя:{message.text}

             # ОТВЕТ

             Твой ответ: 
             """

        text = (message.text or "").lower()

        triggers = [
            "меня зовут",
            "я люблю",
            "мне нравится",
            "мой любимый"
            ]

        for trigger in triggers:

            if trigger in text:

                save_memory(
                    user_id, message.text)
               
                break

     

            print("OLLAMA")
        response = requests.post("http://localhost:11434/api/generate",
         json={
             "model": "qwen2.5:3b",
             "prompt": prompt,
             "stream": False,
             "options":{
                 "temperature": 0.65
                 }
         }
         )

        
        data = response.json()
        answer = data.get("response", "Нет ответа от моделм")
        answer = answer.replace("Аврора:","").strip()
        answer = answer.replace("Пользователь:", "").strip()
        bot.send_message(
            message.chat.id,
            answer
        )

    except Exception as e:

        bot.send_message(
            message.chat.id,
            f"Ошибка: {e}"
        )


bot.polling()