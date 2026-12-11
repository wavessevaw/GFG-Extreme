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
const { name } = JSON.parse(fs.readFileSync(path.join(here, "..", "plugin.json"), "utf8"));
fs.writeFileSync(target, `const manifest = ${JSON.stringify({ name })};\n` + fs.readFileSync(path.join(here, "shim.js"), "utf8") + "\n" + out.outputFiles[0].text);
console.log("built", target);
