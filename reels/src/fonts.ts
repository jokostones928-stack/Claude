import "@fontsource/newsreader/500.css";
import "@fontsource/newsreader/600.css";
import "@fontsource/newsreader/500-italic.css";
import "@fontsource/caveat/700.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import { continueRender, delayRender } from "remotion";

const handle = delayRender("fonts");
Promise.all(
  [
    "500 40px Newsreader",
    "600 40px Newsreader",
    "italic 500 40px Newsreader",
    "700 40px Caveat",
    "500 40px Inter",
    "600 40px Inter",
  ].map((f) => document.fonts.load(f, "Rubicon“”№é")),
)
  .then(() => document.fonts.ready)
  .then(() => continueRender(handle))
  .catch(() => continueRender(handle));
