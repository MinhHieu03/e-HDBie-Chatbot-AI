import { useState } from "react";
import logo from "./assets/logo.jpg";
import webbackground from "./assets/webbackground.jpg"
import Chat from "./Chat";
import Voice from "./Voice";
import "./App.css";

function App() {
  const [mode, setMode] = useState("home");

  if (mode === "chat") return <Chat onBack={() => setMode("home")} />;
  if (mode === "voice") return <Voice onBack={() => setMode("home")} />;

  return (
    <div className="welcome-screen">
      <div className="welcome-box">
        <img src={logo} alt="Logo" className="logo-img" />
        <h1 className="welcome-title">e-HDBie Assistant</h1>
        <p className="welcome-subtitle">
          Trợ lý ảo của ngân hàng HDBank, sẵn sàng đồng hành và hỗ trợ bạn 24/7
        </p>

        <button className="btn talk-btn" onClick={() => setMode("chat")}>
          💬 Chatbot
        </button>
        <button
          className="btn chat-btn"
          onClick={() => window.open("https://hdbank.com.vn/", "_blank")}
        >
          🏠 Homepage
        </button>
        <button className="btn image-btn" onClick={() => setMode("voice")}>
          🎤 Voice Assistant
        </button>
      </div>
    </div>
  );
}

export default App;
