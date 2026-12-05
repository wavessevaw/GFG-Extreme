import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const here = path.dirname(fileURLToPath(import.meta.url));
async function loadEsbuild() {
  for (const spec of ["esbuild"]) {
    try { return await import(spec); } catch (e) {}
  }
  throw new Error("esbuild not found (npm i -D esbuild)");
}
const { build } = await loadEsbuild();
const out = await build({ entryPoints: [path.join(here, "src/app.js")], bundle: true, format: "esm", write: false, target: "es2020" });
const target = process.argv[2] || path.join(here, "..", "dist", "index.js");
const manifest = JSON.parse(fs.readFileSync(path.join(here, "..", "plugin.json"), "utf8"));
const shim = fs.readFileSync(path.join(here, "shim.js"), "utf8");
if (!shim.includes("__GFG_PLUGIN_MANIFEST__") || !manifest.name) throw new Error("Missing Decky manifest identity");
fs.writeFileSync(target, shim.replace("__GFG_PLUGIN_MANIFEST__", JSON.stringify(manifest)) + "\n" + out.outputFiles[0].text);
console.log("built", target);
