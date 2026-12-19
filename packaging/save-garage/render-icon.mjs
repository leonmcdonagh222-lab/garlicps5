// Renders an SVG profile picture to a PNG app icon.
// Usage: node packaging/save-garage/render-icon.mjs <in.svg> <out.png> <size>
import { createRequire } from "node:module";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname } from "node:path";

const require = createRequire(import.meta.url);
const { Resvg } = require("@resvg/resvg-js");

const [, , src, out, size] = process.argv;
if (!src || !out || !size) {
  console.error("Usage: render-icon.mjs <in.svg> <out.png> <size>");
  process.exit(1);
}

const svg = readFileSync(src, "utf8");
const resvg = new Resvg(svg, { fitTo: { mode: "width", value: Number(size) } });
mkdirSync(dirname(out), { recursive: true });
writeFileSync(out, resvg.render().asPng());
console.log("Wrote", out);
