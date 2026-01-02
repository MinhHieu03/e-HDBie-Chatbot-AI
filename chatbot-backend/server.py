from flask import Flask, request, jsonify
from flask_cors import CORS
from app import detect_intent_text  # import hàm đã có

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "*"}})  # cho phép React gọi API

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_message = data.get("message", "")
    bot_reply = detect_intent_text(user_message)
    return jsonify({"reply": bot_reply})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

