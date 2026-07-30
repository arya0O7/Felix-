/* J.A.R.V.I.S. Voice Assistant — typewriter greeting. */

import { useEffect, useState } from "react";

const GREETINGS = [
  "Good evening, sir.",
  "At your service.",
  "All systems nominal.",
  "How may I assist you today?",
  "I've been monitoring the markets.",
];

export default function JarvisPrompt({ visible }: { visible: boolean }) {
  const [text, setText] = useState("");

  useEffect(() => {
    if (visible) {
      const msg = GREETINGS[Math.floor(Math.random() * GREETINGS.length)];
      setText("");
      let i = 0;
      const t = setInterval(() => {
        if (i <= msg.length) {
          setText(msg.slice(0, i));
          i++;
        } else {
          clearInterval(t);
        }
      }, 30);
      return () => clearInterval(t);
    } else {
      setText("");
    }
  }, [visible]);

  if (!visible || !text) return null;

  return (
    <div style={{
      position: "fixed", bottom: 60, right: 40, zIndex: 1000,
      background: "rgba(0,20,40,0.8)",
      border: "1px solid rgba(0,212,255,0.3)",
      padding: "16px 24px",
      backdropFilter: "blur(8px)",
      fontFamily: "'Share Tech Mono', monospace",
      fontSize: 14,
      color: "var(--jarvis-cyan)",
      textShadow: "0 0 10px var(--jarvis-cyan)",
      boxShadow: "0 0 30px rgba(0,212,255,0.1)",
    }}>
      <span>{text}</span>
      <span style={{ animation: "blink 1s infinite" }}>▌</span>
    </div>
  );
}
