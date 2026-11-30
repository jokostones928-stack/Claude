export type Line = { text: string; say?: string };

type Base = { lines: Line[] };
export type HookScene = Base & { type: "hook"; headline: string; accent?: string };
export type NoteScene = Base & {
  type: "note";
  sketch: "columns" | "map";
  kicker: string;
  headline: string;
  notes: string[];
  stamp?: string;
};
export type QuoteScene = Base & {
  type: "quote";
  sketch: "dice";
  quote: string;
  translation: string;
  attribution: string;
};
export type TimelineScene = Base & {
  type: "timeline";
  kicker: string;
  headline: string;
  events: { year: string; label: string; accent?: boolean }[];
};
export type ListScene = Base & {
  type: "list";
  kicker: string;
  headline: string;
  accent?: string;
  items: string[];
  punch: string;
};
export type OutroScene = Base & { type: "outro"; headline: string; cta: string };

export type Scene = HookScene | NoteScene | QuoteScene | TimelineScene | ListScene | OutroScene;

export type Episode = { id: string; number: number; title: string; scenes: Scene[] };

// Every scene component receives the frame at which each narration line starts.
export type SceneProps<S extends Scene> = { scene: S; cues: number[]; duration: number };
