import {
  Chart,
  ArcElement,
  Tooltip,
  Legend,
  DoughnutController
} from "chart.js";
import { useState, useEffect, useRef } from "react";

Chart.register(ArcElement, Tooltip, Legend, DoughnutController);

const COLORS = {
  primary: "#006e27",
  primaryLight: "#00e55b",
  primaryBg: "#e6f7ed",
  orange: "#fb7800",
  orangeBg: "#fff3e8",
  error: "#ba1a1a",
  errorBg: "#ffdad6",
  surface: "#f8f9fa",
  surfaceContainer: "#edeeef",
  surfaceHigh: "#e7e8e9",
  border: "#d4d7d3",
  onSurface: "#191c1d",
  onSurfaceMuted: "#5a6b5a",
  white: "#ffffff",
};

const SENTIMENT_DATA = {
  positive: 70,
  neutral: 15,
  negative: 15,
};

function SentimentDoughnut({ data }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current) return;

    const ctx = canvasRef.current.getContext("2d");
    if (!ctx) return;

    // Destroy previous instance before creating a new one
    if (chartRef.current) {
      chartRef.current.destroy();
      chartRef.current = null;
    }

    chartRef.current = new Chart(ctx, {
      type: "doughnut",
      data: {
        labels: ["Positive", "Neutral", "Negative"],
        datasets: [
          {
            data: [data.positive, data.neutral, data.negative],
            backgroundColor: [COLORS.primary, COLORS.orange, COLORS.error],
            borderWidth: 0,
            hoverOffset: 6,
          },
        ],
      },
      options: {
        cutout: "68%",
        responsive: true,
        maintainAspectRatio: true,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => ` ${ctx.label}: ${ctx.raw}%`,
            },
            backgroundColor: "#1a1c1d",
            titleColor: "#e1e3e4",
            bodyColor: "#b0b8af",
            padding: 10,
            cornerRadius: 8,
          },
        },
        animation: {
          animateRotate: true,
          duration: 900,
          easing: "easeInOutQuart",
        },
      },
    });

    return () => {
      if (chartRef.current) {
        chartRef.current.destroy();
        chartRef.current = null;
      }
    };
  }, [data]);

  return (
  <div style={{ width: 220, height: 220, margin: "0 auto", position: "relative" }}>
    <canvas ref={canvasRef} />
    <div
      style={{
        position: "absolute",
        top: 0, left: 0, right: 0, bottom: 0,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        pointerEvents: "none",
      }}
    >
      <span style={{ fontFamily: "Sora, sans-serif", fontSize: 32, fontWeight: 800, color: COLORS.primary, lineHeight: 1 }}>
        {data.positive}%
      </span>
      <span style={{ fontFamily: "Sora, sans-serif", fontSize: 10, fontWeight: 700, color: COLORS.onSurfaceMuted, letterSpacing: "0.12em", textTransform: "uppercase", marginTop: 4 }}>
        Positive
      </span>
    </div>
  </div>
);
}

function Tag({ label, delta, type }) {
  const styles = {
    positive: {
      bg: COLORS.primaryBg,
      border: COLORS.primary,
      text: COLORS.primary,
      deltaColor: COLORS.primary,
    },
    neutral: {
      bg: COLORS.surfaceContainer,
      border: COLORS.border,
      text: COLORS.onSurfaceMuted,
      deltaColor: COLORS.onSurfaceMuted,
    },
    negative: {
      bg: COLORS.errorBg,
      border: COLORS.error,
      text: COLORS.error,
      deltaColor: COLORS.error,
    },
  }[type];

  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 6,
        padding: "5px 12px",
        borderRadius: 9999,
        background: styles.bg,
        border: `1px solid ${styles.border}`,
      }}
    >
      <span
        style={{
          fontFamily: "Sora, sans-serif",
          fontSize: 10,
          fontWeight: 700,
          letterSpacing: "0.1em",
          textTransform: "uppercase",
          color: styles.text,
        }}
      >
        {label}
      </span>
      {delta && (
        <span
          style={{
            fontFamily: "Sora, sans-serif",
            fontSize: 10,
            fontWeight: 700,
            color: styles.deltaColor,
          }}
        >
          {delta}
        </span>
      )}
    </div>
  );
}

function TopicRow({ icon, name, sub, score, type }) {
  const accentColor = type === "positive" ? COLORS.primary : COLORS.orange;
  const [hovered, setHovered] = useState(false);

  return (
    <div
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        padding: "12px 14px",
        borderRadius: 8,
        background: COLORS.surface,
        border: `1px solid ${hovered ? accentColor : COLORS.surfaceHigh}`,
        cursor: "default",
        transition: "border-color 0.18s ease",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <span style={{ fontSize: 18 }}>{icon}</span>
        <div>
          <p
            style={{
              fontFamily: "Sora, sans-serif",
              fontSize: 13,
              fontWeight: 700,
              color: COLORS.onSurface,
              margin: 0,
            }}
          >
            {name}
          </p>
          <p
            style={{
              fontFamily: "Sora, sans-serif",
              fontSize: 10,
              fontWeight: 700,
              color: COLORS.onSurfaceMuted,
              letterSpacing: "0.08em",
              textTransform: "uppercase",
              margin: "2px 0 0",
            }}
          >
            {sub}
          </p>
        </div>
      </div>
      <span
        style={{
          fontFamily: "Sora, sans-serif",
          fontSize: 20,
          fontWeight: 800,
          color: accentColor,
        }}
      >
        {score}
      </span>
    </div>
  );
}

function Card({ children, style = {}, leftAccent = false }) {
  return (
    <div
      style={{
        background: COLORS.white,
        border: `1px solid ${COLORS.border}`,
        borderRadius: 10,
        boxShadow: "0 2px 8px rgba(0,0,0,0.04)",
        borderLeft: leftAccent ? `5px solid ${COLORS.primary}` : undefined,
        ...style,
      }}
    >
      {children}
    </div>
  );
}

function Label({ children, style = {} }) {
  return (
    <span
      style={{
        fontFamily: "Sora, sans-serif",
        fontSize: 10,
        fontWeight: 700,
        letterSpacing: "0.18em",
        textTransform: "uppercase",
        color: COLORS.onSurfaceMuted,
        ...style,
      }}
    >
      {children}
    </span>
  );
}

export default function SentimaDashboard() {
  const [text, setText] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [file, setFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [data, setData] = useState(SENTIMENT_DATA);
  const [summary, setSummary] = useState("");
  const [topics, setTopics] = useState([]);

  const handleAnalyze = async () => {

  setAnalyzing(true);
  await new Promise(
  resolve => setTimeout(resolve, 50)
  );
 
  try {

    const response = await fetch("http://127.0.0.1:8000/chunks", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        source: text,
      }),
    });

    const result = await response.json();

    // Handle backend errors
    if (result.error) {

      alert(result.error);

      setAnalyzing(false);

      return;
    }

    console.log(result);

    setAnalysisResult({
      verdict: result.label.toUpperCase(),
      score: Math.round(result.score * 100),
      verdictColor:
        result.label === "positive"
          ? COLORS.primary
          : result.label === "negative"
          ? COLORS.error
          : COLORS.orange,
    });

    setData({
      positive: result.positive,
      neutral: result.neutral,
      negative: result.negative,
    });

    setSummary(result.summary);

    setTopics(result.topics.keywords);

  } catch (error) {

    console.log(error);

    alert("Something went wrong");

  } finally {

    setAnalyzing(false);
  }
};
const handleFileUpload = async () => {

  if (!file) {

    alert("Please select a file");

    return;
  }

  setAnalyzing(true);

  try {

    const formData = new FormData();

    formData.append("file", file);

    const response = await fetch(
      "http://127.0.0.1:8000/upload",
      {
        method: "POST",
        body: formData,
      }
    );

    const result = await response.json();

    if (result.error) {

      alert(result.error);

      setAnalyzing(false);

      return;
    }

    console.log(result);

    setAnalysisResult({
      verdict: result.label.toUpperCase(),
      score: Math.round(result.score * 100),
      verdictColor:
        result.label === "positive"
          ? COLORS.primary
          : result.label === "negative"
          ? COLORS.error
          : COLORS.orange,
    });

    setData({
      positive: result.positive,
      neutral: result.neutral,
      negative: result.negative,
    });

    setSummary(result.summary);

    setTopics(result.topics.keywords);

  } catch (error) {

    console.log(error);

    alert("Something went wrong");

  } finally {

    setAnalyzing(false);
  }
};
  return (
    <div
      style={{
        background: COLORS.surface,
        minHeight: "100vh",
        fontFamily: "Inter, sans-serif",
        padding: "40px 24px",
      }}
    >
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Sora:wght@600;700;800&family=Inter:wght@400;600&display=swap');
        * { box-sizing: border-box; }
        textarea:focus { outline: 2px solid ${COLORS.primary}; outline-offset: -2px; }
        .analyze-btn:hover { background: ${COLORS.primary} !important; color: white !important; }
        .analyze-btn:active { transform: scale(0.97); }
        .upload-btn:hover { background: ${COLORS.surfaceContainer} !important; }
      `}</style>

      <div style={{ maxWidth: 1160, margin: "0 auto" }}>
        {/* Header */}
        <header style={{ marginBottom: 40 }}>
          <h1
            style={{
              fontFamily: "Sora, sans-serif",
              fontSize: 36,
              fontWeight: 800,
              color: COLORS.primary,
              letterSpacing: "-0.02em",
              margin: 0,
            }}
          >
            Sentima
          </h1>

        </header>

        {/* Main Grid */}
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "minmax(0,1fr) 340px",
            gap: 28,
            alignItems: "start",
          }}
        >
          {/* LEFT COLUMN */}
          <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
            {/* Distribution Overview */}
            <Card style={{ padding: 32 }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  borderBottom: `1px solid ${COLORS.surfaceContainer}`,
                  paddingBottom: 16,
                  marginBottom: 32,
                }}
              >
                <h3
                  style={{
                    fontFamily: "Sora, sans-serif",
                    fontSize: 22,
                    fontWeight: 700,
                    color: COLORS.onSurface,
                    margin: 0,
                  }}
                >
                  Distribution Overview
                </h3>
                <Label>Real-time Data</Label>
              </div>

              <SentimentDoughnut data={data} />

              <div
                style={{
                  display: "flex",
                  justifyContent: "center",
                  gap: 28,
                  marginTop: 28,
                  flexWrap: "wrap",
                }}
              >
                {[
                  { color: COLORS.primary, label: "Positive", val: data.positive },
                  { color: COLORS.orange, label: "Neutral", val: data.neutral },
                  { color: COLORS.error, label: "Negative", val: data.negative },
                ].map(({ color, label, val }) => (
                  <div key={label} style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <div
                      style={{ width: 10, height: 10, borderRadius: "50%", background: color }}
                    />
                    <span
                      style={{
                        fontFamily: "Sora, sans-serif",
                        fontSize: 13,
                        fontWeight: 700,
                        color: COLORS.onSurface,
                      }}
                    >
                      {label} ({val}%)
                    </span>
                  </div>
                ))}
              </div>

              {analysisResult && (
                <div
                  style={{
                    marginTop: 24,
                    padding: "14px 18px",
                    borderRadius: 8,
                    background: COLORS.surfaceContainer,
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "space-between",
                  }}
                >
                  <Label>Analysis Result</Label>
                  <span
                    style={{
                      fontFamily: "Sora, sans-serif",
                      fontSize: 14,
                      fontWeight: 700,
                      color: analysisResult.verdictColor,
                    }}
                  >
                    {analysisResult.verdict} · Score {analysisResult.score}
                  </span>
                </div>
              )}
            </Card>

            {/* Live Analysis Engine */}
            <Card style={{ padding: 32 }}>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  marginBottom: 24,
                }}
              >
                <h3
                  style={{
                    fontFamily: "Sora, sans-serif",
                    fontSize: 22,
                    fontWeight: 700,
                    color: COLORS.onSurface,
                    margin: 0,
                    display: "flex",
                    alignItems: "center",
                    gap: 10,
                  }}
                >
                  <span
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: 8,
                      background: COLORS.primaryBg,
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 18,
                    }}
                  >
                    🧠
                  </span>
                  Live Analysis Engine
                </h3>
                <span
                  style={{
                    fontFamily: "Sora, sans-serif",
                    fontSize: 10,
                    fontWeight: 700,
                    letterSpacing: "0.08em",
                    textTransform: "uppercase",
                    background: COLORS.surfaceHigh,
                    color: COLORS.onSurfaceMuted,
                    padding: "4px 10px",
                    borderRadius: 6,
                  }}
                >
                  Model v4.2 Active
                </span>
              </div>

              <textarea
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Enter text or brand mentions for instant sentiment extraction..."
                style={{
                  width: "100%",
                  height: 140,
                  background: COLORS.white,
                  border: `1.5px solid ${COLORS.border}`,
                  borderRadius: 8,
                  padding: "14px 16px",
                  fontFamily: "Inter, sans-serif",
                  fontSize: 15,
                  color: COLORS.onSurface,
                  resize: "none",
                  lineHeight: 1.6,
                  transition: "border-color 0.15s",
                }}
              />
               <input
                type="file"
                id="fileUpload"
                style={{ display: "none" }}
                onChange={async (e) => {

  const selectedFile = e.target.files[0];

  if (!selectedFile) return;

  setFile(selectedFile);

  const formData = new FormData();

  formData.append("file", selectedFile);

  setAnalyzing(true);

  try {

    const response = await fetch(
      "http://127.0.0.1:8000/upload",
      {
        method: "POST",
        body: formData,
      }
    );

    const result = await response.json();

    if (result.error) {

      alert(result.error);

      return;
    }

    setAnalysisResult({
      verdict: result.label.toUpperCase(),
      score: Math.round(result.score * 100),
      verdictColor:
        result.label === "positive"
          ? COLORS.primary
          : result.label === "negative"
          ? COLORS.error
          : COLORS.orange,
    });

    setData({
      positive: result.positive,
      neutral: result.neutral,
      negative: result.negative,
    });

    setSummary(result.summary);

    setTopics(result.topics.keywords);

  } catch (error) {

    console.log(error);

    alert("Upload failed");

  } finally {

    setAnalyzing(false);
  }
}}
               
                />
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  marginTop: 16,
                }}
              >
                <div style={{ display: "flex", gap: 10 }}>
                {["📎 Upload", "🔗 Link"].map((label) => (
                 <button
                 key={label}
                 className="upload-btn"

                 
                 onClick={() => {

                 if (label === "🔗 Link") {

                 handleAnalyze();

                 } else {

                   document
                   .getElementById("fileUpload")
                   .click();

                  } }}

                style={{
                padding: "8px 16px",
                border: `1.5px solid ${COLORS.border}`,
                borderRadius: 8,
                background: "transparent",
                fontFamily: "Sora, sans-serif",
                fontSize: 11,
                fontWeight: 700,
                letterSpacing: "0.08em",
                textTransform: "uppercase",
                color: COLORS.onSurface,
                cursor: "pointer",
                transition: "background 0.15s",
                }} 
                >
               {label}
                </button>
             ))}
               </div>
                <button
                  onClick={handleAnalyze}
                  disabled={analyzing || !text.trim()}
                  className="analyze-btn"
                  style={{
                    padding: "12px 32px",
                    background: COLORS.primaryBg,
                    color: COLORS.primary,
                    border: `1.5px solid ${COLORS.primary}`,
                    borderRadius: 8,
                    fontFamily: "Sora, sans-serif",
                    fontSize: 12,
                    fontWeight: 800,
                    letterSpacing: "0.1em",
                    textTransform: "uppercase",
                    cursor: analyzing || !text.trim() ? "default" : "pointer",
                    opacity: !text.trim() ? 0.5 : 1,
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    transition: "all 0.2s ease",
                  }}
                >
                  {analyzing ? (
                    <>
                      <span
                        style={{
                          display: "inline-block",
                          width: 14,
                          height: 14,
                          border: `2px solid ${COLORS.primary}`,
                          borderTopColor: "transparent",
                          borderRadius: "50%",
                          animation: "spin 0.7s linear infinite",
                        }}
                      />
                      Analyzing
                    </>
                  ) : (
                    <>Analyze 🚀</>
                  )}
                </button>
              </div>
            </Card>
          </div>

          {/* RIGHT COLUMN */}
          <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
            {/* Overall Sentiment Score */}
            <Card leftAccent style={{ padding: 24 }}>
              <Label style={{ color: COLORS.primary }}>Overall Sentiment</Label>
              <div style={{ margin: "16px 0 20px" }}>
                <div style={{ display: "flex", alignItems: "baseline", gap: 12 }}>
                  <span
                    style={{
                      fontFamily: "Sora, sans-serif",
                      fontSize: 56,
                      fontWeight: 800,
                      color: COLORS.primary,
                      letterSpacing: "-0.03em",
                      lineHeight: 1,
                    }}
                  >
                    {analysisResult ? analysisResult.score : "84.2"}
                  </span>
                  <span
                    style={{
                      fontFamily: "Sora, sans-serif",
                      fontSize: 12,
                      fontWeight: 700,
                      color: COLORS.primary,
                      background: COLORS.primaryBg,
                      padding: "3px 10px",
                      borderRadius: 9999,
                    }}
                  >
                    +2.4%
                  </span>
                </div>
              </div>
              <div
                style={{
                  width: "100%",
                  height: 10,
                  background: COLORS.surfaceContainer,
                  borderRadius: 9999,
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    height: "100%",
                    width: `${analysisResult ? analysisResult.score : 84.2}%`,
                    background: `linear-gradient(90deg, ${COLORS.primary}, ${COLORS.primaryLight})`,
                    borderRadius: 9999,
                    transition: "width 0.8s cubic-bezier(0.34, 1.56, 0.64, 1)",
                  }}
                />
              </div>
              <p
                style={{
                  fontFamily: "Sora, sans-serif",
                  fontSize: 10,
                  fontWeight: 700,
                  letterSpacing: "0.16em",
                  textTransform: "uppercase",
                  color: COLORS.onSurfaceMuted,
                  marginTop: 12,
                }}
              >
                Stability index: HIGH
              </p>
            </Card>

            {/* Summary Findings */}
            <Card style={{ padding: 22 }}>
              <Label style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 14 }}>
                <span>📋</span> Summary Findings
              </Label>
              <p
               style={{
               fontSize: 14,
               color: COLORS.onSurface,
               lineHeight: 1.7,
                margin: "0 0 12px",
                maxHeight: 180, 
                overflowY: "auto",
                paddingRight: 6,  
               }}
               >
               {summary}
               </p>
            </Card>

            {/* Trending Topics */}
            <Card style={{ padding: 22 }}>
              <Label style={{ marginBottom: 16, display: "block" }}>Trending Topics</Label>

              <div
                style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 20 }}
              >
               {topics.map((topic, index) => (
               <Tag
               key={index}
               label={topic}
              type="positive"
               />
               ))}
              </div>

              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
               {topics.map((topic, index) => (
                <TopicRow
                key={index}
                icon="📌"
                name={topic}
                sub="Detected Topic"
               type="positive"
                />
               ))}
               </div>
              
            </Card>
          </div>
        </div>
      </div>

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}
