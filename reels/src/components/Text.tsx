import React from "react";
import { Easing, interpolate, useCurrentFrame } from "remotion";
import { theme } from "../theme";
import { Rough } from "./Rough";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// Handwriting that appears letter by letter, as if being written.
export const Handwrite: React.FC<{
  text: string;
  from?: number;
  size?: number;
  color?: string;
  cps?: number; // characters per second
  style?: React.CSSProperties;
}> = ({ text, from = 0, size = 64, color = theme.ink, cps = 26, style }) => {
  const frame = useCurrentFrame();
  const shown = Math.max(0, Math.floor(((frame - from) / 30) * cps));
  return (
    <div style={{ fontFamily: theme.hand, fontWeight: 700, fontSize: size, lineHeight: 1.1, color, whiteSpace: "pre-wrap", ...style }}>
      <span>{text.slice(0, shown)}</span>
      <span style={{ opacity: 0 }}>{text.slice(shown)}</span>
    </div>
  );
};

// Serif headline. Words rise in one by one; the accent phrase gets a red pencil underline.
export const Headline: React.FC<{
  text: string;
  accent?: string;
  from?: number;
  size?: number;
  italic?: boolean;
  align?: "left" | "center";
  style?: React.CSSProperties;
}> = ({ text, accent, from = 0, size = 104, italic = false, align = "left", style }) => {
  const frame = useCurrentFrame();
  const words = text.split(" ");
  const accentWords = accent ? accent.split(" ") : [];
  const start = accent ? findRun(words, accentWords) : -1;
  const stagger = 4;
  const underlineAt = from + words.length * stagger + 6;

  return (
    <div
      style={{
        fontFamily: theme.serif,
        fontWeight: italic ? 500 : 600,
        fontStyle: italic ? "italic" : "normal",
        fontSize: size,
        lineHeight: 1.08,
        letterSpacing: "-0.02em",
        color: theme.ink,
        textAlign: align,
        ...style,
      }}
    >
      {words.map((w, i) => {
        const t = interpolate(frame, [from + i * stagger, from + i * stagger + 12], [0, 1], {
          ...clamp,
          easing: Easing.out(Easing.cubic),
        });
        const isAccent = start >= 0 && i >= start && i < start + accentWords.length;
        return (
          <span
            key={i}
            style={{
              display: "inline-block",
              position: "relative",
              marginRight: "0.24em",
              opacity: t,
              transform: `translateY(${(1 - t) * 26}px)`,
            }}
          >
            {w}
            {isAccent ? <Underline from={underlineAt + (i - start) * 5} seed={i + 3} /> : null}
          </span>
        );
      })}
    </div>
  );
};

const findRun = (words: string[], run: string[]) => {
  const norm = (s: string) => s.toLowerCase().replace(/[^\p{L}\p{N}-]/gu, "");
  for (let i = 0; i + run.length <= words.length; i++) {
    if (run.every((r, j) => norm(words[i + j]).startsWith(norm(r)))) return i;
  }
  return -1;
};

const Underline: React.FC<{ from: number; seed: number }> = ({ from, seed }) => (
  <svg
    viewBox="0 0 300 22"
    preserveAspectRatio="none"
    style={{ position: "absolute", display: "block", left: "-2%", bottom: "-0.04em", width: "104%", height: 22, overflow: "visible" }}
  >
    <Rough draw={(g, o) => g.line(4, 11, 296, 9, o)} seed={seed} color={theme.accent} width={6} roughness={1.6} from={from} over={10} />
  </svg>
);

// Small uppercase label above a headline.
export const Kicker: React.FC<{ text: string; from?: number }> = ({ text, from = 0 }) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        fontFamily: theme.sans,
        fontWeight: 600,
        fontSize: 30,
        letterSpacing: "0.2em",
        textTransform: "uppercase",
        color: theme.accent,
        opacity: interpolate(frame, [from, from + 10], [0, 1], clamp),
        marginBottom: 22,
      }}
    >
      {text}
    </div>
  );
};

// The author's signature, written out and underlined. It closes every episode.
export const Signature: React.FC<{ from?: number; size?: number; color?: string }> = ({
  from = 0,
  size = 120,
  color = theme.ink,
}) => {
  const w = size * 0.42 * theme.author.length;
  return (
    <div style={{ position: "relative", display: "inline-block" }}>
      <Handwrite text={theme.author} from={from} size={size} color={color} cps={14} />
      <svg width={w} height={40} viewBox={`0 0 ${w} 40`} style={{ position: "absolute", left: -10, bottom: -30 }}>
        <Rough
          draw={(g, o) => g.curve([[6, 22], [w * 0.3, 12], [w * 0.62, 24], [w - 12, 10]], o)}
          from={from + 24}
          over={14}
          seed={41}
          color={theme.accent}
          width={5}
        />
      </svg>
    </div>
  );
};
