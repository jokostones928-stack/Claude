import React from "react";
import { Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Captions, Masthead, Paper, SceneFade } from "./components/Frame";
import "./fonts";
import { SceneView } from "./scenes";
import { FPS } from "./theme";
import type { Episode as EpisodeData } from "./types";

const LEAD = 8; // frames of silence before the narration of each scene
const TAIL = 20; // frames after it
const OUTRO_HOLD = 45; // extra frames on the last scene

export type EpisodeProps = { episode: EpisodeData; timing: number[][] };

// Scene lengths come from the narration audio: change the voice or the script,
// regenerate the audio, and the whole video re-times itself.
export const layout = ({ episode, timing }: EpisodeProps) => {
  let at = 0;
  const scenes = episode.scenes.map((scene, i) => {
    let t = LEAD;
    const cues = timing[i].map((d) => {
      const c = Math.round(t);
      t += d * FPS;
      return c;
    });
    const duration = Math.round(t) + TAIL + (i === episode.scenes.length - 1 ? OUTRO_HOLD : 0);
    const start = at;
    at += duration;
    return { scene, cues, duration, start };
  });
  return { scenes, total: at };
};

export const Episode: React.FC<EpisodeProps> = (props) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const { scenes } = layout(props);
  return (
    <Paper>
      <Masthead number={props.episode.number} title={props.episode.title} progress={frame / durationInFrames} />
      {scenes.map(({ scene, cues, duration, start }, i) => (
        <Sequence key={i} from={start} durationInFrames={duration}>
          <SceneFade duration={duration}>
            <SceneView scene={scene} cues={cues} duration={duration} />
          </SceneFade>
          <Captions lines={scene.lines} cues={cues} duration={duration} />
          <Sequence from={LEAD}>
            <Audio src={staticFile(`audio/${props.episode.id}/scene-${i}.mp3`)} />
          </Sequence>
        </Sequence>
      ))}
    </Paper>
  );
};
