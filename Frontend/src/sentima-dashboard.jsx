import {
  Chart,
  ArcElement,
  CategoryScale,
  Filler,
  Tooltip,
  Legend,
  DoughnutController,
  LinearScale,
  LineController,
  LineElement,
  PointElement
} from "chart.js";
import { useState, useEffect, useRef, useCallback } from "react";

Chart.register(
  ArcElement,
  CategoryScale,
  Filler,
  Tooltip,
  Legend,
  DoughnutController,
  LinearScale,
  LineController,
  LineElement,
  PointElement
);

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
  positive: 0,
  neutral: 0,
  negative: 0,
};

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

function SentimentDoughnut({ data, onChartReady }) {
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
    if (onChartReady) {
      onChartReady(chartRef.current);
    }

    return () => {
      if (onChartReady) {
        onChartReady(null);
      }
      if (chartRef.current) {
        chartRef.current.destroy();
        chartRef.current = null;
      }
    };
  }, [data, onChartReady]);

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

function SentimentTimeline({ timeline, onChartReady }) {
  const canvasRef = useRef(null);
  const chartRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current || !timeline.length) return;

    const ctx = canvasRef.current.getContext("2d");
    if (!ctx) return;

    if (chartRef.current) {
      chartRef.current.destroy();
      chartRef.current = null;
    }

    const values = timeline.map((item) => {
      if (typeof item.weighted_score === "number") return item.weighted_score;
      if (item.label === "positive") return item.score || 0;
      if (item.label === "negative") return -(item.score || 0);
      return 0;
    });

    chartRef.current = new Chart(ctx, {
      type: "line",
      data: {
        labels: timeline.map((item, index) => `Chunk ${item.chunk || index + 1}`),
        datasets: [
          {
            data: values,
            borderColor: COLORS.primary,
            backgroundColor: "rgba(0, 110, 39, 0.12)",
            borderWidth: 2,
            pointRadius: 4,
            pointHoverRadius: 5,
            pointBackgroundColor: values.map((value) => (
              value > 0.2 ? COLORS.primary : value < -0.2 ? COLORS.error : COLORS.orange
            )),
            tension: 0.35,
            fill: true,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
          x: {
            grid: { display: false },
            ticks: {
              color: COLORS.onSurfaceMuted,
              maxRotation: 0,
              autoSkip: true,
              maxTicksLimit: 6,
            },
          },
          y: {
            min: -1,
            max: 1,
            grid: { color: COLORS.surfaceHigh },
            ticks: {
              color: COLORS.onSurfaceMuted,
              callback: (value) => {
                if (value === 1) return "Positive";
                if (value === 0) return "Neutral";
                if (value === -1) return "Negative";
                return "";
              },
            },
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => ` Sentiment: ${Number(ctx.raw).toFixed(2)}`,
            },
            backgroundColor: "#1a1c1d",
            titleColor: "#e1e3e4",
            bodyColor: "#b0b8af",
            padding: 10,
            cornerRadius: 8,
          },
        },
        animation: {
          duration: 700,
          easing: "easeInOutQuart",
        },
      },
    });
    if (onChartReady) {
      onChartReady(chartRef.current);
    }

    return () => {
      if (onChartReady) {
        onChartReady(null);
      }
      if (chartRef.current) {
        chartRef.current.destroy();
        chartRef.current = null;
      }
    };
  }, [timeline, onChartReady]);

  return (
    <div style={{ height: 240, position: "relative" }}>
      <canvas ref={canvasRef} />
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
  const doughnutChartRef = useRef(null);
  const timelineChartRef = useRef(null);
  const [text, setText] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [file, setFile] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [data, setData] = useState(SENTIMENT_DATA);
  const [summary, setSummary] = useState("");
  const [topics, setTopics] = useState([]);
  const [sentimentTimeline, setSentimentTimeline] = useState([]);
  const [qaContext, setQaContext] = useState("");
  const [question, setQuestion] = useState("");
  const [qaAnswer, setQaAnswer] = useState("");
  const [qaSource, setQaSource] = useState("");
  const [qaLoading, setQaLoading] = useState(false);

  const handleDoughnutChartReady = useCallback((chart) => {
    doughnutChartRef.current = chart;
  }, []);

  const handleTimelineChartReady = useCallback((chart) => {
    timelineChartRef.current = chart;
  }, []);

  const downloadBlob = (blob, filename) => {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  };

  const pdfEscape = (value) => (
    String(value)
      .replace(/\\/g, "\\\\")
      .replace(/\(/g, "\\(")
      .replace(/\)/g, "\\)")
  );

  const wrapText = (value, maxLength = 92) => {
    const words = String(value || "").replace(/\s+/g, " ").trim().split(" ");
    const lines = [];
    let line = "";

    words.forEach((word) => {
      const nextLine = line ? `${line} ${word}` : word;
      if (nextLine.length > maxLength && line) {
        lines.push(line);
        line = word;
      } else {
        line = nextLine;
      }
    });

    if (line) {
      lines.push(line);
    }

    return lines.length ? lines : [""];
  };

  const chunkPreview = (value, maxLength = 260) => {
    const clean = String(value || "").replace(/\s+/g, " ").trim();
    if (!clean) return "No chunk text available.";
    return clean.length > maxLength ? `${clean.slice(0, maxLength).trim()}...` : clean;
  };

  const buildPdf = (lines) => {
    const pageWidth = 612;
    const pageHeight = 792;
    const marginX = 54;
    const startY = 742;
    const lineHeight = 16;
    const bottomY = 54;
    const pages = [];
    let page = [];
    let y = startY;

    lines.forEach((line) => {
      if (y < bottomY) {
        pages.push(page);
        page = [];
        y = startY;
      }
      page.push({ text: line.text, size: line.size || 11, y });
      y -= line.gap || lineHeight;
    });

    if (page.length) {
      pages.push(page);
    }

    const objects = [];
    objects.push("<< /Type /Catalog /Pages 2 0 R >>");
    objects.push(`<< /Type /Pages /Kids [${pages.map((_, index) => `${3 + index * 2} 0 R`).join(" ")}] /Count ${pages.length} >>`);

    pages.forEach((pageLines, index) => {
      const pageObjectNumber = 3 + index * 2;
      const contentObjectNumber = pageObjectNumber + 1;
      objects.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${pageWidth} ${pageHeight}] /Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> /Contents ${contentObjectNumber} 0 R >>`);

      const stream = pageLines.map((line) => (
        `BT /F1 ${line.size} Tf ${marginX} ${line.y} Td (${pdfEscape(line.text)}) Tj ET`
      )).join("\n");
      objects.push(`<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`);
    });

    let pdf = "%PDF-1.4\n";
    const offsets = [0];
    objects.forEach((object, index) => {
      offsets.push(pdf.length);
      pdf += `${index + 1} 0 obj\n${object}\nendobj\n`;
    });

    const xrefOffset = pdf.length;
    pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
    offsets.slice(1).forEach((offset) => {
      pdf += `${String(offset).padStart(10, "0")} 00000 n \n`;
    });
    pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF`;

    return new Blob([pdf], { type: "application/pdf" });
  };

  const downloadResults = () => {
    if (!analysisResult) {
      alert("Run analysis before downloading results");
      return;
    }

    const lines = [
      { text: "Sentima Analysis Result", size: 20, gap: 28 },
      { text: `Exported At: ${new Date().toLocaleString()}`, size: 10, gap: 22 },
      { text: `Overall Verdict: ${analysisResult.verdict}`, size: 13 },
      { text: `Overall Score: ${analysisResult.score}`, size: 13 },
      { text: `Positive: ${data.positive}%`, size: 11 },
      { text: `Neutral: ${data.neutral}%`, size: 11 },
      { text: `Negative: ${data.negative}%`, size: 11, gap: 24 },
      { text: "Summary", size: 15, gap: 22 },
      ...wrapText(summary || "No summary available.").map((line) => ({ text: line, size: 11 })),
      { text: "", gap: 18 },
      { text: "Topics", size: 15, gap: 22 },
      ...wrapText(topics.length ? topics.join(", ") : "No topics detected.").map((line) => ({ text: line, size: 11 })),
      { text: "", gap: 18 },
      { text: "Sentiment Timeline", size: 15, gap: 22 },
      ...sentimentTimeline.flatMap((item) => [
        {
          text: `Chunk ${item.chunk}: ${item.label} | score ${item.score} | intensity ${item.weighted_score}`,
          size: 10,
          gap: 14,
        },
        ...wrapText(`Text: ${chunkPreview(item.text)}`, 88).map((line) => ({
          text: line,
          size: 9,
          gap: 13,
        })),
        { text: "", gap: 8 },
      ]),
    ];

    if (qaAnswer) {
      lines.push(
        { text: "", gap: 18 },
        { text: "Question Answer", size: 15, gap: 22 },
        ...wrapText(`Question: ${question}`).map((line) => ({ text: line, size: 11 })),
        ...wrapText(`Answer: ${qaAnswer}`).map((line) => ({ text: line, size: 11 })),
        { text: `Source: ${qaSource || "document"}`, size: 10 }
      );
    }

    downloadBlob(
      buildPdf(lines),
      "sentima-analysis-result.pdf"
    );
  };

  const downloadDistributionChart = () => {
    const chart = doughnutChartRef.current;
    if (!chart) {
      alert("Run analysis before downloading this graph");
      return;
    }

    const canvas = document.createElement("canvas");
    canvas.width = 760;
    canvas.height = 460;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    ctx.fillStyle = COLORS.white;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = COLORS.onSurface;
    ctx.font = "700 28px Arial";
    ctx.fillText("Sentiment Distribution", 40, 54);
    ctx.font = "400 14px Arial";
    ctx.fillStyle = COLORS.onSurfaceMuted;
    ctx.fillText("Positive, neutral, and negative share of analyzed content", 40, 80);

    const image = new Image();
    image.onload = () => {
      ctx.drawImage(image, 50, 115, 260, 260);

      const legend = [
        { label: "Positive", value: data.positive, color: COLORS.primary },
        { label: "Neutral", value: data.neutral, color: COLORS.orange },
        { label: "Negative", value: data.negative, color: COLORS.error },
      ];

      legend.forEach((item, index) => {
        const y = 145 + index * 68;
        ctx.fillStyle = item.color;
        ctx.fillRect(370, y - 18, 22, 22);
        ctx.fillStyle = COLORS.onSurface;
        ctx.font = "700 20px Arial";
        ctx.fillText(item.label, 410, y);
        ctx.font = "400 18px Arial";
        ctx.fillText(`${item.value}%`, 410, y + 26);
      });

      ctx.fillStyle = COLORS.onSurfaceMuted;
      ctx.font = "400 12px Arial";
      ctx.fillText("Generated by Sentima", 40, 420);

      canvas.toBlob((blob) => {
        if (blob) {
          downloadBlob(blob, "sentiment-distribution.png");
        }
      }, "image/png");
    };
    image.src = chart.toBase64Image("image/png", 1);
  };

  const downloadChart = (chart, filename) => {
    if (!chart) {
      alert("Run analysis before downloading this graph");
      return;
    }

    const image = chart.toBase64Image("image/png", 1);
    const link = document.createElement("a");
    link.href = image;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
  };

  const handleAnalyze = async () => {

  setAnalyzing(true);
  await new Promise(
  resolve => setTimeout(resolve, 50)
  );
 
  try {

    const response = await fetch(`${API_BASE_URL}/chunks`, {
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
    setSentimentTimeline(result.sentiment_timeline || []);
    setQaContext(result.qa_context || result.summary || "");
    setQuestion("");
    setQaAnswer("");
    setQaSource("");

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
      `${API_BASE_URL}/upload`,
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
    setSentimentTimeline(result.sentiment_timeline || []);
    setQaContext(result.qa_context || result.summary || "");
    setQuestion("");
    setQaAnswer("");
    setQaSource("");

  } catch (error) {

    console.log(error);

    alert("Something went wrong");

  } finally {

    setAnalyzing(false);
  }
};

const handleAskQuestion = async () => {

  if (!question.trim()) {

    alert("Please enter a question");

    return;
  }

  if (!qaContext.trim()) {

    alert("Run analysis before asking questions");

    return;
  }

  setQaLoading(true);
  setQaAnswer("");
  setQaSource("");

  try {

    const response = await fetch(`${API_BASE_URL}/ask`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        question,
        context: qaContext,
      }),
    });

    const result = await response.json();

    if (result.error) {

      alert(result.error);

      return;
    }

    setQaAnswer(result.answer);
    setQaSource(result.source);

  } catch (error) {

    console.log(error);

    alert("Question answering failed");

  } finally {

    setQaLoading(false);
  }
};
  return (
    <div
      style={{
        background: COLORS.surface,
        minHeight: "100vh",
        fontFamily: "Inter, sans-serif",
        padding: "32px clamp(12px, 2vw, 32px)",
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

      <div style={{ width: "100%", maxWidth: 1480, margin: "0 auto" }}>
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
            gridTemplateColumns: "minmax(0,1fr) minmax(320px, 420px)",
            gap: 24,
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

              <SentimentDoughnut data={data} onChartReady={handleDoughnutChartReady} />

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
              {analysisResult && (
                <div
                  style={{
                    marginTop: 14,
                    display: "flex",
                    flexWrap: "wrap",
                    gap: 10,
                  }}
                >
                  <button
                    onClick={downloadResults}
                    className="upload-btn"
                    style={{
                      padding: "8px 12px",
                      border: `1.5px solid ${COLORS.border}`,
                      borderRadius: 8,
                      background: "transparent",
                      fontFamily: "Sora, sans-serif",
                      fontSize: 10,
                      fontWeight: 700,
                      letterSpacing: "0.08em",
                      textTransform: "uppercase",
                      color: COLORS.onSurface,
                      cursor: "pointer",
                    }}
                  >
                    Download Result
                  </button>
                  <button
                    onClick={downloadDistributionChart}
                    className="upload-btn"
                    style={{
                      padding: "8px 12px",
                      border: `1.5px solid ${COLORS.border}`,
                      borderRadius: 8,
                      background: "transparent",
                      fontFamily: "Sora, sans-serif",
                      fontSize: 10,
                      fontWeight: 700,
                      letterSpacing: "0.08em",
                      textTransform: "uppercase",
                      color: COLORS.onSurface,
                      cursor: "pointer",
                    }}
                  >
                    Download Graph
                  </button>
                  {sentimentTimeline.length > 0 && (
                  <button
                    onClick={() => downloadChart(timelineChartRef.current, "sentiment-timeline.png")}
                    className="upload-btn"
                    style={{
                      padding: "8px 12px",
                      border: `1.5px solid ${COLORS.border}`,
                      borderRadius: 8,
                      background: "transparent",
                      fontFamily: "Sora, sans-serif",
                      fontSize: 10,
                      fontWeight: 700,
                      letterSpacing: "0.08em",
                      textTransform: "uppercase",
                      color: COLORS.onSurface,
                      cursor: "pointer",
                    }}
                  >
                    Download Timeline
                  </button>
                  )}
                </div>
              )}
            </Card>

            {sentimentTimeline.length > 0 && (
            <Card style={{ padding: 32 }}>
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  borderBottom: `1px solid ${COLORS.surfaceContainer}`,
                  paddingBottom: 16,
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
                  }}
                >
                  Sentiment Timeline
                </h3>
                <Label>Across Chunks</Label>
              </div>
              <SentimentTimeline
                timeline={sentimentTimeline}
                onChartReady={handleTimelineChartReady}
              />
            </Card>
            )}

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
      `${API_BASE_URL}/upload`,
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
    setSentimentTimeline(result.sentiment_timeline || []);
    setQaContext(result.qa_context || result.summary || "");
    setQuestion("");
    setQaAnswer("");
    setQaSource("");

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
                    {analysisResult ? analysisResult.score : "0"}
                  </span>
                  {analysisResult && (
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
                      {analysisResult.verdict}
                    </span>
                  )}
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
                    width: `${analysisResult ? analysisResult.score : 0}%`,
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
                Stability index: {analysisResult ? "HIGH" : "N/A"}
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
                whiteSpace: "pre-line",
               }}
               >
               {summary}
               </p>
            </Card>

            {summary && (
            <Card style={{ padding: 22 }}>
              <Label style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 14 }}>
                <span>❓</span> Ask From Summary
              </Label>
              <textarea
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask a question about the analyzed document..."
                style={{
                  width: "100%",
                  height: 86,
                  background: COLORS.white,
                  border: `1.5px solid ${COLORS.border}`,
                  borderRadius: 8,
                  padding: "12px 14px",
                  fontFamily: "Inter, sans-serif",
                  fontSize: 14,
                  color: COLORS.onSurface,
                  resize: "none",
                  lineHeight: 1.5,
                }}
              />
              <button
                onClick={handleAskQuestion}
                disabled={qaLoading || !question.trim()}
                className="analyze-btn"
                style={{
                  marginTop: 12,
                  width: "100%",
                  padding: "10px 16px",
                  background: COLORS.primaryBg,
                  color: COLORS.primary,
                  border: `1.5px solid ${COLORS.primary}`,
                  borderRadius: 8,
                  fontFamily: "Sora, sans-serif",
                  fontSize: 11,
                  fontWeight: 800,
                  letterSpacing: "0.1em",
                  textTransform: "uppercase",
                  cursor: qaLoading || !question.trim() ? "default" : "pointer",
                  opacity: !question.trim() ? 0.5 : 1,
                }}
              >
                {qaLoading ? "Answering..." : "Ask Question"}
              </button>
              {qaAnswer && (
                <div
                  style={{
                    marginTop: 14,
                    padding: "12px 14px",
                    borderRadius: 8,
                    background: COLORS.surface,
                    border: `1px solid ${COLORS.surfaceHigh}`,
                  }}
                >
                  <p
                    style={{
                      fontSize: 14,
                      color: COLORS.onSurface,
                      lineHeight: 1.65,
                      margin: 0,
                      whiteSpace: "pre-wrap",
                    }}
                  >
                    {qaAnswer}
                  </p>
                  {qaSource && (
                    <p
                      style={{
                        fontFamily: "Sora, sans-serif",
                        fontSize: 10,
                        fontWeight: 700,
                        color: COLORS.onSurfaceMuted,
                        letterSpacing: "0.1em",
                        textTransform: "uppercase",
                        margin: "10px 0 0",
                      }}
                    >
                      Source: {qaSource}
                    </p>
                  )}
                </div>
              )}
            </Card>
            )}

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
