import { useState, useEffect, useRef } from "react";
import axios from "axios";
import "./App.css";
import { PieChart, Pie, Cell, Tooltip, Legend, ResponsiveContainer } from "recharts";
import chatui from "./assets/chatui.jpg"

function Chat({ onBack }) {
  const [messages, setMessages] = useState([
    {
      from: "bot",
      text: "Xin chào! Mình là e-HDBie, trợ lý ảo của HDBank. Mình luôn sẵn sàng hỗ trợ bạn tra cứu thông tin, thực hiện giao dịch, hoặc giải đáp mọi thắc mắc liên quan đến sản phẩm và dịch vụ của HDBank.",
    },
  ]);
  const [input, setInput] = useState("");
  const [isTyping, setIsTyping] = useState(false);
  const [logs, setLogs] = useState([]);
  const [activeTab, setActiveTab] = useState("log");
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim()) return;
    const userMsg = { from: "user", text: input };
    setMessages((prev) => [...prev, userMsg]);
    setIsTyping(true);
    const msg = input;
    setInput("");

    try {
      const res = await axios.post("/chat", { message: msg });
      const { reply, intent, confidence } = res.data;
      setMessages((prev) => [...prev, { from: "bot", text: reply }]);
      setLogs((prev) => [
        ...prev,
        {
          user: msg,
          reply,
          intent: intent || "unknown",
          confidence: confidence || "N/A",
          time: new Date().toLocaleTimeString(),
        },
      ]);
    } catch (e) {
      setMessages((prev) => [
        ...prev,
        { from: "bot", text: "⚠️ Xin lỗi, hệ thống đang gặp sự cố." },
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  // Dữ liệu biểu đồ intent
  const intentCount = logs.reduce((acc, log) => {
    acc[log.intent] = (acc[log.intent] || 0) + 1;
    return acc;
  }, {});
  const chartData = Object.entries(intentCount).map(([intent, count]) => ({
    name: intent,
    value: count,
  }));
  const COLORS = ["#0088FE", "#00C49F", "#FFBB28", "#FF8042", "#8884d8", "#82ca9d"];

  return (
    <div className="chat-layout"
    style={{
      backgroundImage: `url(${chatui})`,
      backgroundSize: "cover",
      backgroundPosition: "center",
      backgroundRepeat: "no-repeat",
    }}>
      {/* VÙNG CHAT */}
      <div className="chat-container">
        <header className="chat-header">
          <span className="chat-title">💬 Chat with e-HDBie Assistant</span>
          <button className="back-btn" onClick={onBack}>
            ⬅ Quay lại
          </button>
        </header>

        <main className="chat-body">
          {messages.map((msg, i) => (
            <div key={i} className={`chat-bubble ${msg.from}`}
            dangerouslySetInnerHTML={{ __html: msg.text }}
            ></div>
          ))}

          {isTyping && <div className="chat-bubble bot typing">...</div>}
          <div ref={messagesEndRef} />
        </main>

        <footer className="chat-input-area">
          <input
            type="text"
            placeholder="Nhập tin nhắn..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && sendMessage()}
          />
          <button onClick={sendMessage}>➤</button>
        </footer>
      </div>

      {/* VÙNG LOG + BIỂU ĐỒ */}
      <div className="log-panel">
        <div className="log-tabs">
          <button
            className={activeTab === "log" ? "active" : ""}
            onClick={() => setActiveTab("log")}
          >
            🧠 Log Intent
          </button>
          <button
            className={activeTab === "chart" ? "active" : ""}
            onClick={() => setActiveTab("chart")}
          >
            📊 Biểu đồ Intent
          </button>
        </div>

        {activeTab === "log" ? (
          <div className="log-list custom-scrollbar">
            {logs.slice().reverse().map((log, i) => (
              <div key={i} className="log-item-new">
                <div className="log-item-header">
                  <span>🕒 {log.time}</span> 🎯 <b>{log.intent}</b>
                </div>
                <div className="log-item-body">
                  <div>
                    👤 {log.user}
                  </div>

                  <div
                    className="log-reply"
                    dangerouslySetInnerHTML={{ __html: log.reply }}
                  />
                  <span
                    className={`confidence-badge ${
                      log.confidence === "N/A"
                        ? "na"
                        : parseFloat(log.confidence) >= 0.8
                        ? "high"
                        : "low"
                    }`}
                  >
                    Confidence: {log.confidence}
                  </span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="chart-view">
            <h3 className="chart-title-new">Phân tích tỷ lệ Intent</h3>
            <div className="chart-container">
              <ResponsiveContainer width="100%" height={400}>
                <PieChart>
                  <Pie
                    data={chartData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={120}
                    label={({ name, percent }) =>
                      `${name} (${(percent * 100).toFixed(0)}%)`
                    }
                  >
                    {chartData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip formatter={(value) => [`${value} lượt`, "Số lần xuất hiện"]} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default Chat;
