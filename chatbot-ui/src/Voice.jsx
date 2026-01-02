import { useState, useEffect } from "react";
import axios from "axios";
import "./css/Voice.css";
import voiceui from "./assets/voiceui.jpg";

const SpeechRecognition =
  window.SpeechRecognition || window.webkitSpeechRecognition;
const recognition = SpeechRecognition ? new SpeechRecognition() : null;

if (recognition) {
  recognition.continuous = false;
  recognition.lang = "vi-VN";
  recognition.interimResults = false;
}

function Voice({ onBack }) {
  const [listening, setListening] = useState(false);
  const [messages, setMessages] = useState([
    {
      from: "bot",
      text: "Xin chào! Mình là <b>e-HDBie</b>, trợ lý ảo của HDBank.<br>🎤 Hãy nói điều bạn muốn mình hỗ trợ nhé!",
    },
  ]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!recognition) return;

    recognition.onresult = (e) => {
      const transcript = e.results[0][0].transcript;
      handleVoiceInput(transcript);
      setListening(false);
    };

    recognition.onend = () => setListening(false);
  }, []);

  const startListening = () => {
    if (!recognition) {
      alert("Trình duyệt của bạn không hỗ trợ Voice Recognition!");
      return;
    }
    setListening(true);
    recognition.start();
  };

  const speak = (msg) => {
    const synth = window.speechSynthesis;
    const utter = new SpeechSynthesisUtterance(
      // loại bỏ thẻ HTML khi đọc
      msg.replace(/<[^>]+>/g, "")
    );
    utter.lang = "vi-VN";
    synth.speak(utter);
  };

  const handleVoiceInput = async (msg) => {
    setMessages((prev) => [...prev, { from: "user", text: msg }]);
    setLoading(true);

    try {
      const res = await axios.post("/chat", { message: msg });
      const { reply } = res.data;

      setMessages((prev) => [...prev, { from: "bot", text: reply }]);
      speak(reply);
    } catch {
      const errorMsg = "⚠️ Xin lỗi, hệ thống đang gặp sự cố.";
      setMessages((prev) => [...prev, { from: "bot", text: errorMsg }]);
      speak(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="voice-screen"
      style={{ "--background-image-url": `url(${voiceui})` }}
    >
      <div className="voice-container">
        <div className="voice-header">
          <h2>e-HDBie Voice Assistant</h2>
          <p>
            {listening
              ? "🎙️ Đang nghe..."
              : "Nhấn nút để bắt đầu nói cùng e-HDBie"}
          </p>
        </div>

        <div className="voice-chat-box">
          {messages.map((msg, index) => (
            <div
              key={index}
              className={`voice-bubble ${
                msg.from === "bot" ? "bot" : "user"
              }`}
              // 🔥 QUAN TRỌNG: render HTML giống chat
              dangerouslySetInnerHTML={{ __html: msg.text }}
            />
          ))}

          {loading && (
            <div className="voice-bubble bot typing">
              ⏳ Đang phản hồi...
            </div>
          )}
        </div>

        <div className="voice-controls">
          <button
            className={`mic-btn ${listening ? "active" : ""}`}
            onClick={startListening}
          >
            🎤
          </button>
        </div>

        <button className="back-btn" onClick={onBack}>
          ⬅ Quay lại
        </button>
      </div>
    </div>
  );
}

export default Voice;
