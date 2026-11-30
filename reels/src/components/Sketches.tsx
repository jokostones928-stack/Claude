import React from "react";
import { theme } from "../theme";
import { Rough } from "./Rough";
import { Handwrite } from "./Text";

type P = { cues: number[] };
type Pt = [number, number];

const wave = (y: number, x0: number, x1: number, amp: number, n: number): Pt[] =>
  Array.from({ length: n + 1 }, (_, i) => [x0 + ((x1 - x0) * i) / n, y + (i % 2 ? -amp : amp)] as Pt);

// A river: two banks and a few ripples.
export const River: React.FC<P> = () => (
  <svg width={912} height={360} viewBox="0 0 912 360">
    <Rough draw={(g, o) => g.curve(wave(90, 10, 900, 26, 6), o)} from={4} over={26} seed={1} width={6} />
    <Rough draw={(g, o) => g.curve(wave(250, 10, 900, 26, 6), o)} from={14} over={26} seed={2} width={6} />
    {[
      [150, 170],
      [380, 150],
      [560, 190],
      [760, 165],
    ].map(([x, y], i) => (
      <Rough
        key={i}
        draw={(g, o) => g.curve([[x, y], [x + 28, y - 12], [x + 56, y], [x + 84, y - 12]], o)}
        from={34 + i * 5}
        over={10}
        seed={10 + i}
        color={theme.accent}
        width={4}
      />
    ))}
  </svg>
);

// A Roman temple front, standing in for the Senate.
export const Columns: React.FC<P> = () => {
  const cols = [150, 290, 430, 570];
  return (
    <svg width={760} height={470} viewBox="0 0 760 470">
      <Rough draw={(g, o) => g.linearPath([[90, 150], [380, 30], [670, 150], [90, 150]], o)} from={4} over={22} seed={1} />
      <Rough draw={(g, o) => g.rectangle(110, 150, 540, 34, o)} from={18} over={14} seed={2} />
      {cols.map((x, i) => (
        <Rough
          key={x}
          draw={(g, o) => [g.line(x, 190, x, 390, o), g.line(x + 46, 190, x + 46, 390, o)]}
          from={28 + i * 5}
          over={12}
          seed={3 + i}
        />
      ))}
      <Rough draw={(g, o) => g.rectangle(90, 392, 580, 26, o)} from={50} over={12} seed={8} />
      <Rough draw={(g, o) => g.line(50, 440, 710, 440, o)} from={58} over={10} seed={9} />
    </svg>
  );
};

// The Rubicon as a border: Gaul above, Italy below, and the crossing.
export const BorderMap: React.FC<P & { stamp?: string }> = ({ cues, stamp }) => (
  <div style={{ position: "relative", width: 912, height: 600 }}>
    <svg width={912} height={600} viewBox="0 0 912 600" style={{ position: "absolute" }}>
      <Rough draw={(g, o) => g.curve(wave(270, 10, 900, 22, 6), o)} from={6} over={24} seed={1} width={6} />
      <Rough draw={(g, o) => g.curve(wave(330, 10, 900, 22, 6), o)} from={12} over={24} seed={2} width={6} />
      {/* Caesar's camp */}
      <Rough draw={(g, o) => g.linearPath([[400, 150], [440, 80], [480, 150], [400, 150]], o)} from={28} over={12} seed={3} />
      {/* The crossing */}
      <Rough
        draw={(g, o) => g.line(440, 175, 440, 440, o)}
        from={cues[1]}
        over={30}
        seed={4}
        color={theme.accent}
        width={8}
      />
      <Rough
        draw={(g, o) => g.linearPath([[408, 405], [440, 448], [472, 405]], o)}
        from={cues[1] + 26}
        over={8}
        seed={5}
        color={theme.accent}
        width={8}
      />
      {/* Rome */}
      <Rough draw={(g, o) => [g.line(600, 490, 640, 530, o), g.line(640, 490, 600, 530, o)]} from={34} over={10} seed={6} />
    </svg>
    <Handwrite text="GALIA" from={30} size={72} color={theme.muted} style={{ position: "absolute", left: 30, top: 80 }} />
    <Handwrite text="ITALIA" from={38} size={72} color={theme.muted} style={{ position: "absolute", left: 30, top: 400 }} />
    <Handwrite text="Roma" from={44} size={60} style={{ position: "absolute", left: 660, top: 478 }} />
    <Handwrite text="Rubicon" from={20} size={56} color={theme.ink} style={{ position: "absolute", left: 660, top: 190 }} />
    <Handwrite text="Caesar + Legiun XIII" from={cues[1] - 14} size={52} color={theme.accent} style={{ position: "absolute", left: 500, top: 86, whiteSpace: "nowrap" }} />
    {stamp ? (
      <Handwrite
        text={stamp}
        from={cues[2]}
        size={84}
        color={theme.accent}
        style={{ position: "absolute", left: 0, right: 0, top: 560, textAlign: "center", transform: "rotate(-3deg)" }}
      />
    ) : null}
  </div>
);

// A thrown die.
export const Dice: React.FC<P> = () => {
  const pips: Pt[] = [
    [150, 150],
    [250, 150],
    [200, 200],
    [150, 250],
    [250, 250],
  ];
  return (
    <svg width={520} height={400} viewBox="0 0 520 400">
      <g transform="rotate(-12 200 200)">
        <Rough draw={(g, o) => g.rectangle(100, 100, 200, 200, o)} from={4} over={20} seed={1} width={6} />
        {pips.map(([x, y], i) => (
          <Rough
            key={i}
            draw={(g, o) => g.circle(x, y, 26, { ...o, fill: theme.ink })}
            from={20 + i * 3}
            over={5}
            seed={2 + i}
            width={3}
            boil={false}
          />
        ))}
      </g>
      {[0, 1, 2].map((i) => (
        <Rough
          key={i}
          draw={(g, o) => g.curve([[360 + i * 34, 120 + i * 10], [396 + i * 34, 200], [360 + i * 34, 280 - i * 10]], o)}
          from={34 + i * 4}
          over={8}
          seed={20 + i}
          color={theme.accent}
          width={5}
        />
      ))}
    </svg>
  );
};
