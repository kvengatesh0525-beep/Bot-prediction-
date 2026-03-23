import requests
import time

# ===== CONFIG =====
BOT_TOKEN = "7780560232:AAFv2NS0cQxTLmBQkY7_8HX_rVG4trXf7I0"
CHANNEL_ID = -1003812831691

SEND_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

current_api = "https://draw.ar-lottery01.com/WinGo/WinGo_30S.json"
history_api = "https://draw.ar-lottery01.com/WinGo/WinGo_30S/GetHistoryIssuePage.json"

# ===== STATE =====
last_period = None
last_prediction = None
last_entry = None

wins = 0
loss = 0

win_streak = 0
loss_streak = 0

max_loss_streak = 0
prev_max_loss_streak = 0
max_loss_count = 0

max_streak_history = []   # ⭐ NEW

# ===== HELPER =====
def classify(n):
    return "BIG" if n >= 5 else "SMALL"

# ===== LOGIC =====
def predict(nums):

    bs = ["B" if n >= 5 else "S" for n in nums]

    scoreB = 0
    scoreS = 0
    pattern = "Random"
    strength = "Weak"

    last = bs[0]

    # 🐉 Dragon
    streak_count = 1
    for i in range(len(bs)-1):
        if bs[i] == bs[i+1]:
            streak_count += 1
        else:
            break

    if streak_count >= 5:
        pattern = "🔥 Overheat Dragon"
        if last == "B": scoreS += 6
        else: scoreB += 6
        strength = "Strong"

    elif streak_count >= 3:
        pattern = "🐉 Dragon"
        if last == "B": scoreB += 4
        else: scoreS += 4
        strength = "Strong"

    # 🔄 Zigzag
    elif bs[0]!=bs[1] and bs[1]!=bs[2] and bs[2]!=bs[3]:
        pattern = "🔄 Zigzag"
        if last == "B": scoreS += 3
        else: scoreB += 3
        strength = "Medium"

    # ⚖️ Balance
    big = bs.count("B")
    small = bs.count("S")

    if big >= 7:
        scoreS += 3
        pattern = "⚖️ Big Overload"
    elif small >= 7:
        scoreB += 3
        pattern = "⚖️ Small Overload"

    prediction = "BIG" if scoreB > scoreS else "SMALL"

    total = scoreB + scoreS
    confidence = (max(scoreB, scoreS)/total)*100 if total else 50

    entry = "GO" if confidence >= 55 else "SKIP"

    return prediction, pattern, confidence, strength, entry, bs


# ===== SEND =====
def send(msg):
    requests.post(SEND_URL, data={
        "chat_id": CHANNEL_ID,
        "text": msg
    })


# ===== MAIN LOOP =====
while True:
    try:
        current = requests.get(current_api).json()
        history = requests.get(history_api).json()

        period = current["current"]["issueNumber"]

        data = history["data"]["list"][:10]
        nums = [int(x["number"]) for x in data]

        latest_result = classify(nums[0])

        # ===== RESULT CHECK =====
        if last_prediction is not None and last_entry == "GO":

            if latest_result == last_prediction:
                wins += 1
                win_streak += 1
                loss_streak = 0
                status = "🟢 WIN"

            else:
                loss += 1
                loss_streak += 1
                win_streak = 0
                status = "🔴 LOSE"

                # ⭐ MAX LOSS TRACK
                if loss_streak > max_loss_streak:
                    prev_max_loss_streak = max_loss_streak
                    max_loss_streak = loss_streak
                    max_loss_count = 1

                    # ⭐ ADD TO HISTORY
                    max_streak_history.append(max_loss_streak)

                elif loss_streak == max_loss_streak:
                    max_loss_count += 1

            total = wins + loss
            accuracy = (wins / total) * 100 if total > 0 else 0

            # ⭐ FORMAT HISTORY
            history_text = ""
            for i, val in enumerate(max_streak_history, 1):
                history_text += f"{i}. Max Streak: {val}\n"

            result_msg = f"""
📢 RESULT UPDATE

🆔 Period: {last_period}
🎯 Prediction: {last_prediction}
📊 Result: {latest_result}

🏆 Status: {status}

📊 Stats:
✔ Wins: {wins}
❌ Loss: {loss}
📈 Accuracy: {accuracy:.1f}%

🔥 Current Win Streak: {win_streak}
📉 Current Loss Streak: {loss_streak}

⚠️ Max Loss Streak: {max_loss_streak}
📌 Previous Max Loss: {prev_max_loss_streak}
🔁 Max Loss Count: {max_loss_count}

📚 Max Streak History:
{history_text}
"""
            send(result_msg)

        # ===== PREVENT DUPLICATE =====
        if period == last_period:
            time.sleep(5)
            continue

        prediction, pattern, confidence, strength, entry, bs = predict(nums)

        message = f"""
🎯 Wingo Prediction

🆔 Period: {period}

🔢 Last 10: {' '.join(map(str, nums))}
📊 Pattern: {' '.join(bs)}

🎯 Prediction: {prediction}
🧠 Logic: {pattern}
📈 Confidence: {confidence:.1f}%
💪 Strength: {strength}
🚦 Entry: {entry}
"""
        send(message)

        last_prediction = prediction
        last_period = period
        last_entry = entry

    except Exception as e:
        print("❌ Error:", e)

    time.sleep(30)
