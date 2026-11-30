import React from "react";
import { Composition } from "remotion";
import caesar from "../episodes/caesar.json";
import caesarTiming from "../episodes/caesar.timing.json";
import { Episode, type EpisodeProps, layout } from "./Episode";
import { FPS, HEIGHT, WIDTH } from "./theme";
import type { Episode as EpisodeData } from "./types";

// To add an episode: write episodes/<id>.json, generate its audio, and register it here.
const episodes: { name: string; props: EpisodeProps }[] = [
  { name: "Jejak-Caesar", props: { episode: caesar as EpisodeData, timing: caesarTiming } },
];

export const Root: React.FC = () => (
  <>
    {episodes.map(({ name, props }) => (
      <Composition
        key={name}
        id={name}
        component={Episode}
        defaultProps={props}
        durationInFrames={layout(props).total}
        fps={FPS}
        width={WIDTH}
        height={HEIGHT}
      />
    ))}
  </>
);
