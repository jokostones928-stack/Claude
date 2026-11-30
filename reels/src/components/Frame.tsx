import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { SAFE, theme } from "../theme";
import type { Line } from "../types";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Off-white notebook paper with a faint dot grid.
export const Paper: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ backgroundColor: theme.paper }}>
    <AbsoluteFill
      style={{
        backgroundImage: `radial-gradient(${theme.faint} 2.2px, transparent 2.6px)`,
        backgroundSize: "54px 54px",
        backgroundPosition: "27px 27px",
      }}
    />
    {children}
  </AbsoluteFill>
);

// Masthead shown on every scene: series and episode on the left, author on the right.
export const Masthead: React.FC<{ number: number; title: string; progress: number }> = ({
  number,
  title,
  progress,
}) => (
  <div style={{ position: "absolute", top: SAFE.top, left: SAFE.side, right: SAFE.side }}>
    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
      <div style={{ fontFamily: theme.sans, fontWeight: 600, fontSize: 28, letterSpacing: "0.18em", color: theme.ink }}>
        {theme.series.toUpperCase()} <span style={{ color: theme.accent }}>№{String(number).padStart(2, "0")}</span>
        <span style={{ color: theme.muted, fontWeight: 500 }}> · {title.toUpperCase()}</span>
      </div>
      <div style={{ fontFamily: theme.hand, fontWeight: 700, fontSize: 44, color: theme.ink, lineHeight: 1 }}>
        {theme.author}
      </div>
    </div>
    <div style={{ marginTop: 18, height: 3, background: theme.faint }}>
      <div style={{ width: `${progress * 100}%`, height: 3, background: theme.ink }} />
    </div>
  </div>
);

// Fades a scene's content in and out so scenes change like turning a page.
export const SceneFade: React.FC<{ duration: number; children: React.ReactNode }> = ({ duration, children }) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, 8, duration - 8, duration], [0, 1, 1, 0], clamp);
  return <AbsoluteFill style={{ opacity }}>{children}</AbsoluteFill>;
};

// The area between the masthead and the captions, where each scene lays out its content.
export const Stage: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <div
    style={{
      position: "absolute",
      top: SAFE.top + 130,
      left: SAFE.side,
      right: SAFE.side,
      height: 1010,
      display: "flex",
      flexDirection: "column",
      ...style,
    }}
  >
    {children}
  </div>
);

const chunk = (text: string, max = 30) => {
  const out: string[] = [];
  let cur = "";
  for (const w of text.split(" ")) {
    if (cur && (cur + " " + w).length > max) {
      out.push(cur);
      cur = w;
    } else {
      cur = cur ? cur + " " + w : w;
    }
  }
  if (cur) out.push(cur);
  return out;
};

// Captions follow the narration: each line is cut into short phrases,
// timed by their share of the line's length.
export const Captions: React.FC<{ lines: Line[]; cues: number[]; duration: number }> = ({ lines, cues, duration }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  let active = "";
  lines.forEach((line, i) => {
    const start = cues[i];
    const end = (cues[i + 1] ?? duration) - Math.round(0.2 * fps);
    if (frame < start || frame >= (cues[i + 1] ?? duration)) return;
    const parts = chunk(line.text);
    const total = parts.reduce((n, p) => n + p.length, 0);
    let acc = start;
    for (const p of parts) {
      const len = ((end - start) * p.length) / total;
      if (frame >= acc) active = p;
      acc += len;
    }
  });
  if (!active) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: SAFE.side,
        right: SAFE.side,
        top: 1390,
        textAlign: "center",
        fontFamily: theme.sans,
        fontWeight: 600,
        fontSize: 46,
        lineHeight: 1.2,
        color: theme.ink,
      }}
    >
      <span style={{ background: theme.paper, padding: "6px 18px", boxShadow: `0 0 0 3px ${theme.paper}` }}>{active}</span>
    </div>
  );
};
