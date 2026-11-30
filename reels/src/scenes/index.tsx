import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { Stage } from "../components/Frame";
import { Rough } from "../components/Rough";
import { BorderMap, Columns, Dice, River } from "../components/Sketches";
import { Handwrite, Headline, Kicker, Signature } from "../components/Text";
import { theme } from "../theme";
import type {
  HookScene,
  ListScene,
  NoteScene,
  OutroScene,
  QuoteScene,
  Scene,
  SceneProps,
  TimelineScene,
} from "../types";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

const Hook: React.FC<SceneProps<HookScene>> = ({ scene, cues }) => (
  <Stage style={{ justifyContent: "center", gap: 70 }}>
    <Headline text={scene.headline} accent={scene.accent} from={4} size={124} />
    <River cues={cues} />
  </Stage>
);

const Note: React.FC<SceneProps<NoteScene>> = ({ scene, cues }) => {
  const big = scene.headline.length <= 8;
  return (
    <Stage style={{ gap: 26 }}>
      <div>
        <Kicker text={scene.kicker} from={2} />
        <Headline text={scene.headline} from={4} size={big ? 200 : 92} />
      </div>
      {scene.sketch === "columns" ? (
        <div style={{ alignSelf: "center" }}>
          <Columns cues={cues} />
        </div>
      ) : (
        <BorderMap cues={cues} stamp={scene.stamp} />
      )}
      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {scene.notes.map((n, i) => {
          const last = i === scene.notes.length - 1;
          return (
            <Handwrite
              key={i}
              text={(last ? "" : "– ") + n}
              from={cues[i] + (i === 0 ? 70 : 10)}
              size={last ? 76 : 62}
              color={last ? theme.accent : theme.ink}
              style={last ? { marginTop: 8, transform: "rotate(-2deg)", transformOrigin: "left" } : undefined}
            />
          );
        })}
      </div>
    </Stage>
  );
};

const Quote: React.FC<SceneProps<QuoteScene>> = ({ scene, cues }) => {
  const frame = useCurrentFrame();
  const q = cues[1];
  return (
    <Stage style={{ justifyContent: "center", alignItems: "center", gap: 40 }}>
      <Dice cues={cues} />
      <Headline text={`“${scene.quote}”`} from={q} size={128} italic align="center" />
      <Handwrite text={scene.translation} from={q + 26} size={88} color={theme.accent} />
      <div
        style={{
          fontFamily: theme.sans,
          fontWeight: 500,
          fontSize: 30,
          color: theme.muted,
          opacity: interpolate(frame, [q + 44, q + 56], [0, 1], clamp),
        }}
      >
        — {scene.attribution}
      </div>
    </Stage>
  );
};

const Timeline: React.FC<SceneProps<TimelineScene>> = ({ scene, cues }) => {
  const frame = useCurrentFrame();
  const top = 30;
  const step = 168;
  const h = top + step * (scene.events.length - 1) + 30;
  return (
    <Stage style={{ gap: 50 }}>
      <div>
        <Kicker text={scene.kicker} from={2} />
        <Headline text={scene.headline} from={4} size={92} />
      </div>
      <div style={{ position: "relative", height: h }}>
        <svg width={80} height={h} viewBox={`0 0 80 ${h}`} style={{ position: "absolute", left: 0, top: 0 }}>
          <Rough
            draw={(g, o) => g.line(40, 6, 40, h - 6, o)}
            from={10}
            over={Math.max(30, cues[cues.length - 1] - 10)}
            seed={1}
            width={5}
            boil={false}
          />
          {scene.events.map((e, i) => (
            <Rough
              key={i}
              draw={(g, o) =>
                g.circle(40, top + i * step, 34, { ...o, fill: e.accent ? theme.accent : theme.paper })
              }
              from={cues[i] + 2}
              over={8}
              seed={5 + i}
              color={e.accent ? theme.accent : theme.ink}
              width={5}
            />
          ))}
        </svg>
        {scene.events.map((e, i) => {
          const t = interpolate(frame, [cues[i] + 4, cues[i] + 16], [0, 1], clamp);
          return (
            <div key={i} style={{ position: "absolute", left: 110, top: top + i * step - 52 }}>
              <div
                style={{
                  fontFamily: theme.sans,
                  fontWeight: 600,
                  fontSize: 32,
                  letterSpacing: "0.12em",
                  color: e.accent ? theme.accent : theme.muted,
                  opacity: t,
                }}
              >
                {e.year.toUpperCase()}
              </div>
              <div
                style={{
                  fontFamily: theme.serif,
                  fontWeight: 600,
                  fontSize: 66,
                  letterSpacing: "-0.01em",
                  color: e.accent ? theme.accent : theme.ink,
                  opacity: t,
                  transform: `translateX(${(1 - t) * 24}px)`,
                }}
              >
                {e.label}
              </div>
            </div>
          );
        })}
      </div>
    </Stage>
  );
};

const List: React.FC<SceneProps<ListScene>> = ({ scene, cues }) => {
  const span = (cues[2] - cues[1]) / scene.items.length;
  return (
    <Stage style={{ gap: 44 }}>
      <div>
        <Kicker text={scene.kicker} from={2} />
        <Headline text={scene.headline} accent={scene.accent} from={4} size={104} />
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
        {scene.items.map((item, i) => {
          const at = Math.round(cues[1] + i * span);
          return (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 26 }}>
              <svg width={64} height={64} viewBox="0 0 64 64">
                <Rough draw={(g, o) => g.rectangle(8, 8, 46, 46, o)} from={at} over={8} seed={i + 1} width={4} />
                <Rough
                  draw={(g, o) => g.linearPath([[16, 30], [28, 44], [58, 4]], o)}
                  from={at + 10}
                  over={8}
                  seed={i + 7}
                  color={theme.accent}
                  width={6}
                />
              </svg>
              <Handwrite text={item} from={at + 2} size={72} />
            </div>
          );
        })}
      </div>
      <Handwrite
        text={scene.punch}
        from={cues[2]}
        size={78}
        cps={24}
        color={theme.accent}
        style={{ marginTop: 14, transform: "rotate(-1.5deg)", transformOrigin: "left" }}
      />
    </Stage>
  );
};

const Outro: React.FC<SceneProps<OutroScene>> = ({ scene, cues }) => {
  const frame = useCurrentFrame();
  return (
    <Stage style={{ justifyContent: "center", alignItems: "center", gap: 90 }}>
      <Headline text={scene.headline} accent={scene.headline.split(" ")[1]} from={4} size={150} align="center" />
      <Signature from={cues[1] - 20} size={150} />
      <div
        style={{
          marginTop: 30,
          fontFamily: theme.sans,
          fontWeight: 600,
          fontSize: 34,
          letterSpacing: "0.14em",
          textTransform: "uppercase",
          color: theme.muted,
          opacity: interpolate(frame, [cues[1], cues[1] + 12], [0, 1], clamp),
        }}
      >
        {scene.cta}
      </div>
    </Stage>
  );
};

export const SceneView: React.FC<SceneProps<Scene>> = ({ scene, cues, duration }) => {
  switch (scene.type) {
    case "hook":
      return <Hook scene={scene} cues={cues} duration={duration} />;
    case "note":
      return <Note scene={scene} cues={cues} duration={duration} />;
    case "quote":
      return <Quote scene={scene} cues={cues} duration={duration} />;
    case "timeline":
      return <Timeline scene={scene} cues={cues} duration={duration} />;
    case "list":
      return <List scene={scene} cues={cues} duration={duration} />;
    case "outro":
      return <Outro scene={scene} cues={cues} duration={duration} />;
  }
};
