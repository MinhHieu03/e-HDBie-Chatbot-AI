import os
import json
import re
from datetime import datetime, timedelta
from google.cloud import dialogflow
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# -------------------------
# Cấu hình Google Cloud
# -------------------------
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "chatbot-hdbank-key.json"
project_id = "chatbot-hdbank"
session_id = "123456"
language_code = "vi"

session_client = dialogflow.SessionsClient()
session = session_client.session_path(project_id, session_id)

# -------------------------
# Cấu hình đường dẫn dữ liệu
# -------------------------
DATA_PATH = os.path.join(os.path.dirname(__file__), "data")
LOG_FILE = os.path.join(os.path.dirname(__file__), "chat_logs.json")


def load_json(filename):
    """Hàm tiện ích đọc file JSON"""
    with open(os.path.join(DATA_PATH, filename), "r", encoding="utf-8") as f:
        return json.load(f)


# Tải dữ liệu ưu đãi, lãi suất, chi nhánh
uu_dai_data = load_json("uu_dai.json")
lai_suat_data = load_json("lai_suat.json")
chi_nhanh_data = load_json("chi_nhanh.json")

try:
    qna_data = load_json("qna.json")
except FileNotFoundError:
    qna_data = {}

# -------------------------
# Gọi Dialogflow
# -------------------------
def detect_intent_text(text):
    text_input = dialogflow.TextInput(text=text, language_code=language_code)
    query_input = dialogflow.QueryInput(text=text_input)

    response = session_client.detect_intent(
        request={"session": session, "query_input": query_input}
    )

    fulfillment_text = response.query_result.fulfillment_text
    intent_name = (
        response.query_result.intent.display_name
        if response.query_result.intent
        else "No intent"
    )

    return fulfillment_text, intent_name


def handle_qna_intent(user_message):
    with open("data/qna.json", "r", encoding="utf-8") as f:
        qna_data = json.load(f)

    user_message = user_message.lower().strip()

    for question, answer in qna_data.items():
        # dùng regex để kiểm tra các biến thể có chứa dấu, khoảng trắng
        pattern = r"\b" + re.escape(question.lower()) + r"\b"
        if re.search(pattern, user_message):
            return answer

    # thêm xử lý fuzzy matching (gần đúng)
    from difflib import SequenceMatcher
    best_match = None
    best_ratio = 0.7  # ngưỡng khớp 70%
    for question, answer in qna_data.items():
        ratio = SequenceMatcher(None, question.lower(), user_message).ratio()
        if ratio > best_ratio:
            best_ratio = ratio
            best_match = answer

    return best_match

# -------------------------
# 1_Intent: TIME
# -------------------------
def handle_time_intent(user_message):
    from datetime import datetime, timedelta
    import re

    now = datetime.now()
    text = user_message.lower().strip()

    # Mặc định là hôm nay
    target_date = now

    # Nhận diện thời gian theo ngữ cảnh
    if re.search(r"\bhôm\s*kia\b", text):                      # 2 ngày trước
        target_date = now - timedelta(days=2)
    elif re.search(r"\bhôm\s*qua\b", text):                    # 1 ngày trước
        target_date = now - timedelta(days=1)
    elif re.search(r"\bhôm\s*nay\b", text):                    # hôm nay
        target_date = now
    elif re.search(r"\bngày\s*mai\b", text):                   # ngày mai
        target_date = now + timedelta(days=1)
    elif re.search(r"\bmai\s*kia\b", text):                    # 2 ngày sau
        target_date = now + timedelta(days=2)
    elif re.search(r"\bngày\s*kia\b", text):                   # cũng hiểu là 2 ngày sau
        target_date = now + timedelta(days=2)
    elif re.search(r"\b(\d+)\s*hôm\s*nữa\b", text):            # ví dụ "3 hôm nữa"
        n = int(re.search(r"(\d+)\s*hôm\s*nữa", text).group(1))
        target_date = now + timedelta(days=n)
    elif re.search(r"\b(\d+)\s*hôm\s*trước\b", text):          # ví dụ "2 hôm trước"
        n = int(re.search(r"(\d+)\s*hôm\s*trước", text).group(1))
        target_date = now - timedelta(days=n)
    else:
        target_date = now

    # Danh sách thứ trong tuần
    weekdays = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
    weekday_name = weekdays[target_date.weekday()]

    # Lấy giờ hiện tại
    hour = now.hour
    minute = now.minute

    # Xác định prefix cho câu trả lời
    if target_date.date() == now.date():
        prefix = "Hôm nay"
    elif target_date.date() == (now + timedelta(days=1)).date():
        prefix = "Ngày mai"
    elif target_date.date() == (now + timedelta(days=2)).date():
        prefix = "Ngày kia"
    elif target_date.date() == (now - timedelta(days=1)).date():
        prefix = "Hôm qua"
    elif target_date.date() == (now - timedelta(days=2)).date():
        prefix = "Hôm kia"
    else:
        delta = (target_date.date() - now.date()).days
        if delta > 0:
            prefix = f"{delta} hôm nữa"
        else:
            prefix = f"{abs(delta)} hôm trước"

    # Phản hồi cuối cùng
    return (
        f"{prefix} là {weekday_name}, ngày {target_date.day}/{target_date.month}/{target_date.year}, "
        f"hiện tại là {hour} giờ {minute:02d} phút."
    )

# -------------------------
# 2_Intent: ƯU ĐÃI THEO NGÀY
# -------------------------
def handle_uu_dai_intent(message):
    now = datetime.now()
    message_lower = message.lower()

    # Kiểm tra người dùng nói "hôm nay", "ngày mai", "2 hôm nữa"...
    offset = 0
    if "mai" in message_lower:
        offset = 1
    elif "kia" in message_lower:
        offset = 2
    elif "2 hôm" in message_lower:
        offset = 2
    elif "3 hôm" in message_lower:
        offset = 3

    target_date = now + timedelta(days=offset)
    weekday = target_date.weekday()  # 0=Mon .. 6=Sun
    date_str = target_date.strftime("%d/%m/%Y")

    # Kiểm tra ngày đặc biệt
    if date_str in uu_dai_data["special"]:
        return f"🎉 {uu_dai_data['special'][date_str]}"

    # Lấy ưu đãi theo thứ
    uu_dai = uu_dai_data["uu_dai_theo_thu"].get(str(weekday))
    if uu_dai:
        if offset == 0:
            return f"Hôm nay ({date_str}) HDBank có ưu đãi {uu_dai} Bạn đã tham khảo ưu đãi cho riêng mình chưa ạ?"
        elif offset == 1:
            return f"Ngày mai ({date_str}) HDBank có ưu đãi: {uu_dai} Bạn đã tham khảo ưu đãi cho riêng mình chưa ạ?"
        else:
            return f"Vào ngày {date_str}, HDBank có ưu đãi: {uu_dai} Bạn đã tham khảo ưu đãi cho riêng mình chưa ạ?"
    else:
        return "Rất tiếc hiện tại chưa có chương trình khuyến mãi cho ngày đó. Bạn có thể quay lại vào ngày hôm sau được không?"

# -------------------------
# Intent: TRA CỨU LÃI SUẤT
# -------------------------
def handle_lai_suat_intent():
    msg = " <b>Lãi suất hiện tại:</b><br><br>"

    tiet_kiem = lai_suat_data.get("lai_suat_tiet_kiem", {})
    msg += " <b>Lãi suất tiết kiệm bao gồm:</b><br>"
    for ky_han, ls in tiet_kiem.items():
        msg += f"- {ky_han.replace('_', ' ')}: {ls}<br>"

    msg += "<br> <b>Lãi suất vay bao gồm:</b><br>"
    lai_vay = lai_suat_data.get("lai_suat_vay", {})
    for k, v in lai_vay.items():
        msg += f"- {k.replace('_', ' ')}: {v}<br>"

    msg += f"<br>ℹ️ <b>Ghi chú:</b> {lai_suat_data.get('ghi_chu','')}"

    return msg

# -------------------------
# Intent: VỊ TRÍ CHI NHÁNH
# -------------------------
NO_LOCATION_KEYWORDS = [
    "những chi nhánh",
    "các chi nhánh",
    "chi nhánh nào",
    "danh sách chi nhánh",
    "danh sách chi nhánh hdbank",
]

LOCATION_PREPOSITIONS = [" ở ", " tại ", " trong ", " o ", " tai "] 

def contains_location_preposition(text):
    t = " " + text + " "
    return any(prep in t for prep in LOCATION_PREPOSITIONS)

def contains_province_name(text):
    # kiểm tra xem user có nhắc rõ tỉnh/thành trong dữ liệu không
    text_low = text.lower()
    for tinh in chi_nhanh_data.keys():
        if tinh.lower() in text_low:
            return tinh  
    return None

def is_general_branch_question(text):
    text = text.lower().strip()
    # user dùng 1 trong từ khóa chung và không có địa điểm cụ thể
    if any(key in text for key in NO_LOCATION_KEYWORDS):
        if contains_location_preposition(text):
            return False
        if contains_province_name(text):
            return False
        return True
    return False

# Hàm xử lý chi_nhanh
def extract_location_name(text): # Xử lý thông tin địa điểm
    match = re.search(r"(?:ở|tai|tại|trong)\s+([a-zA-ZÀ-Ỹà-ỹ\s]+)", text)
    if match:
        return match.group(1).strip().title()
    return None

# Làm sạch dữ liệu đầu vào
def clean_location(location: str):
    stop_words = ["không", "ko", "k", "?", "."]
    location = location.lower()
    for word in stop_words:
        location = location.replace(word, "")
    return location.strip().title()

def handle_chi_nhanh_intent(user_message):
    text = user_message.lower().strip()

    # 0) Câu hỏi chung -> trả toàn bộ danh sách
    if is_general_branch_question(text) and not contains_province_name(text):
        msg = " <b>Danh sách chi nhánh HDBank:</b><br><br>"

        for tinh, ds in chi_nhanh_data.items():
            msg += f" <b>{tinh}</b><br>"
            for cn in ds:
                msg += (
                    f"- <b>{cn['ten']}</b><br>"
                    f"&nbsp;&nbsp;• Địa chỉ: {cn['dia_chi']}<br>"
                    f"&nbsp;&nbsp;• Điện thoại: {cn.get('dien_thoai', cn.get('sdt','Đang cập nhật'))}<br>"
                )
            msg += "<br>"
        return msg.strip()


    # 1) User nói rõ tên tỉnh/thành có trong data
    tinh_matched = contains_province_name(text)
    if tinh_matched:
        ds = chi_nhanh_data.get(tinh_matched, [])

    if ds:
        msg = f" <b>Chi nhánh tại {tinh_matched}:</b><br><br>"
        for cn in ds:
             msg += (
            f" <b>{cn['ten']}</b><br>"
            f"- Địa chỉ: {cn['dia_chi']}<br>"
            f"- Điện thoại: {cn.get('dien_thoai', cn.get('sdt','Đang cập nhật'))}<br><br>"
        )
        return msg.strip()

    # 2) User hỏi địa danh nhưng KHÔNG có data
    detected_location = extract_location_name(text)
    if detected_location:
        detected_location = clean_location(detected_location)

    if detected_location and detected_location not in chi_nhanh_data:
        return f"Xin lỗi, hiện HDBank chưa có chi nhánh tại {detected_location}."

    # 3) Nếu user có dùng từ 'ở / tại / trong' → tìm chi nhánh theo từ khóa
    if contains_location_preposition(text):
        ket_qua = []
        words = [w for w in re.split(r"\s+|,|\.", text.lower()) if len(w) >= 2]

        for tinh, ds in chi_nhanh_data.items():
            for cn in ds:
                dia = cn["dia_chi"].lower()
                ten = cn["ten"].lower()
                if any(w in dia or w in ten for w in words):
                    ket_qua.append((tinh, cn))

        if ket_qua:
            msg = " Các chi nhánh phù hợp:\n\n"
            for tinh, cn in ket_qua:
                msg += f" {cn['ten']} — {cn['dia_chi']} — {cn.get('dien_thoai', cn.get('sdt',''))}\n"
            return msg.strip()

        # Không có kết quả → xin lỗi
        loc = detected_location if detected_location else "khu vực bạn yêu cầu"
        return f" Xin lỗi, hiện không tìm thấy chi nhánh tại {loc}."

    # 4) Fallback cuối: người dùng không nhắc địa điểm
    msg = " Danh sách chi nhánh HDBank:\n\n"
    for tinh, ds in chi_nhanh_data.items():
        msg += f"=== {tinh} ===\n"
        for cn in ds:
            msg += f"- {cn['ten']} ({cn['dia_chi']}) – {cn.get('dien_thoai', cn.get('sdt',''))}\n"
        msg += "\n"
    return msg.strip()


# -------------------------
# Lưu log
# -------------------------
def save_chat_log(user_message, bot_response, intent_name):
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": user_message,
        "bot": bot_response,
        "intent": intent_name,
    }

    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            logs = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        logs = []

    logs.append(log_entry)

    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)


# -------------------------
# API: /chat
# -------------------------
@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "")
    if not user_message:
        return jsonify({"error": "Thiếu nội dung message"}), 400

    bot_reply, intent_name = detect_intent_text(user_message)

    # --- Xử lý QnA nếu Dialogflow không nhận diện được intent ---
    if intent_name.lower() in ["default fallback intent", "no intent"]:
        qna_answer = handle_qna_intent(user_message)
        if qna_answer:
            bot_reply = qna_answer

    # --- Các intent riêng ---
    if intent_name.lower() == "time":
        bot_reply = handle_time_intent(user_message)
    elif intent_name.lower() == "ask_promotion":
        bot_reply = handle_uu_dai_intent(user_message)
    elif intent_name.lower() == "tra_cuu_lai_suat":
        bot_reply = handle_lai_suat_intent()
    elif intent_name.lower() == "chi_nhanh":
        bot_reply = handle_chi_nhanh_intent(user_message)

    # --- Lưu log ---
    save_chat_log(user_message, bot_reply, intent_name)
    return jsonify({"reply": bot_reply, "intent": intent_name})



# -------------------------
# API: /logs
# -------------------------
@app.route("/logs", methods=["GET"])
def get_logs():
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            logs = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        logs = []
    return jsonify(logs)


if __name__ == "__main__":
    print("🚀 Chatbot API đang chạy tại http://127.0.0.1:5000")
    app.run(port=5000, debug=True)
