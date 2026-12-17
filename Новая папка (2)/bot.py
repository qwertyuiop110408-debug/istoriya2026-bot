import json, os, random, logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

logging.basicConfig(level=logging.INFO)
TOKEN = os.environ["BOT_TOKEN"]

with open("questions.json", encoding="utf-8") as f:
    QUESTIONS = json.load(f)

sessions = {}

def new_session():
    order = list(range(len(QUESTIONS)))
    random.shuffle(order)
    return {"order": order, "pos": 0, "right": 0, "wrong": [], "answered": False}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    sessions[update.effective_user.id] = new_session()
    keyboard = [[InlineKeyboardButton("🎓 Начать тест", callback_data="begin")]]
    await update.message.reply_text(
        f"Привет! Я бот для подготовки по истории России. В базе сейчас {len(QUESTIONS)} вопросов. "
        "Вопросы идут в случайном порядке, в каждом — 4 варианта ответа.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def send_question(chat_id, user_id, context):
    s = sessions[user_id]
    if s["pos"] >= len(s["order"]):
        total = len(s["order"])
        percent = round(s["right"] / total * 100) if total else 0
        text = f"🏁 Тест завершён!\nПравильных: {s['right']} из {total}\nОшибок: {len(s['wrong'])}\nРезультат: {percent}%"
        if s["wrong"]:
            text += "\n\nВопросы для повторения:\n" + "\n".join("• " + QUESTIONS[i]["q"] + "\n  Правильный ответ: " + QUESTIONS[i]["a"] for i in s["wrong"])
        keyboard = [[InlineKeyboardButton("🔄 Пройти ещё раз", callback_data="begin")]]
        await context.bot.send_message(chat_id, text, reply_markup=InlineKeyboardMarkup(keyboard))
        return
    qidx = s["order"][s["pos"]]
    q = QUESTIONS[qidx]
    opts = q["options"][:]
    random.shuffle(opts)
    s["current"] = qidx
    s["correct_option"] = q["a"]
    s["answered"] = False
    keyboard = [[InlineKeyboardButton(opt, callback_data="ans:" + str(n))] for n, opt in enumerate(opts)]
    s["shown_options"] = opts
    await context.bot.send_message(chat_id, f"Вопрос {s['pos']+1}/{len(s['order'])}\n\n{q['q']}", reply_markup=InlineKeyboardMarkup(keyboard))

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    if query.data == "begin":
        sessions[uid] = new_session()
        await query.edit_message_reply_markup(reply_markup=None)
        await send_question(query.message.chat_id, uid, context)
        return
    if uid not in sessions:
        await query.edit_message_text("Нажми /start, чтобы начать.")
        return
    s = sessions[uid]
    if query.data.startswith("ans:"):
        if s.get("answered"):
            return
        s["answered"] = True
        choice = s["shown_options"][int(query.data.split(":")[1])]
        correct = QUESTIONS[s["current"]]["a"]
        if choice == correct:
            s["right"] += 1
            result = "✅ Правильно!"
        else:
            s["wrong"].append(s["current"])
            result = f"❌ Неправильно.\nПравильный ответ: {correct}"
        s["pos"] += 1
        await query.edit_message_text(result)
        keyboard = [[InlineKeyboardButton("➡️ Следующий вопрос", callback_data="next")]]
        await query.message.reply_text("Готов продолжать?", reply_markup=InlineKeyboardMarkup(keyboard))
    elif query.data == "next":
        await query.edit_message_reply_markup(reply_markup=None)
        await send_question(query.message.chat_id, uid, context)

async def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
