import React, { useMemo } from "react";
import rough from "roughjs";
import type { Drawable, Options } from "roughjs/bin/core";
import type { RoughGenerator } from "roughjs/bin/generator";
import { interpolate, useCurrentFrame } from "remotion";
import { theme } from "../theme";

const gen = rough.generator();

// The line "boils": it is redrawn slightly differently a few times per second,
// like frames of a hand-drawn animation. This is the template's signature motion.
const BOIL_EVERY = 6;
const BOIL_VARIANTS = 3;

type Props = {
  draw: (g: RoughGenerator, o: Options) => Drawable | Drawable[];
  from?: number; // frame at which drawing starts
  over?: number; // frames it takes to draw
  seed?: number;
  color?: string;
  width?: number;
  roughness?: number;
  boil?: boolean;
  dashed?: boolean;
};

export const Rough: React.FC<Props> = ({
  draw,
  from = 0,
  over = 20,
  seed = 1,
  color = theme.ink,
  width = 5,
  roughness = 1.3,
  boil = true,
  dashed = false,
}) => {
  const frame = useCurrentFrame();
  const variant = boil ? Math.floor(frame / BOIL_EVERY) % BOIL_VARIANTS : 0;
  const paths = useMemo(() => {
    const o: Options = {
      seed: seed * 10 + variant + 1,
      stroke: color,
      strokeWidth: width,
      roughness,
      bowing: 1.2,
      fillStyle: "solid",
    };
    const d = draw(gen, o);
    return (Array.isArray(d) ? d : [d]).flatMap((x) => gen.toPaths(x));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [variant, seed, color, width, roughness]);

  const p = interpolate(frame, [from, from + over], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  if (p <= 0) return null;

  return (
    <g>
      {paths.map((path, i) => {
        const filled = path.fill && path.fill !== "none";
        if (filled) {
          return <path key={i} d={path.d} fill={path.fill} stroke="none" opacity={p > 0.6 ? 1 : 0} />;
        }
        if (dashed) {
          // A dashed line cannot use the dash trick to draw itself, so it fades in.
          return (
            <path
              key={i}
              d={path.d}
              fill="none"
              stroke={path.stroke}
              strokeWidth={path.strokeWidth}
              strokeLinecap="round"
              strokeDasharray="4 22"
              opacity={p}
            />
          );
        }
        return (
          <path
            key={i}
            d={path.d}
            fill="none"
            stroke={path.stroke}
            strokeWidth={path.strokeWidth}
            strokeLinecap="round"
            strokeLinejoin="round"
            pathLength={1}
            strokeDasharray={1}
            strokeDashoffset={1 - p}
          />
        );
      })}
    </g>
  );
};
