// Frontend smoke test: renders the 3.0 UI (all four tabs) against a mock backend state,
// checks the ring resizes on a tap and a mode tile reaches the backend; fails on page errors.
// Usage: node frontend/harness/smoke.mjs [screenshot-dir]   (GFG_CHROMIUM: a Chromium binary)
import { build } from "esbuild";
import { chromium } from "playwright-core";
import path from "node:path";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../.."), outDir = process.argv[2] || "";
const app = await build({ entryPoints: [path.join(root, "frontend/src/app.js")], bundle: true, format: "iife", globalName: "GFGPlugin", write: false, target: "es2020" });
const rb = await build({ stdin: { contents: 'import * as React from "react"; import { createRoot } from "react-dom/client"; window.React = React; window.__createRoot = createRoot;', resolveDir: root }, bundle: true, format: "iife", write: false, define: { "process.env.NODE_ENV": '"production"' } });
const state={version:"4.1.0-Lite",gate:{state:"ready"},settings:{profiles:{default:{fg:"auto",objective:"autopilot"}},power:{enabled:true},hud:{enabled:true,position:"top-right"},engine:{above_x3:false}},profiles:{active:"default"},live:{game:true,refresh:90,live:{fps:90,real:30,pace:1},engine:{state:"active",cap_fps:30},governor:{tdp_w:8,ceiling_w:15},sensors:{temp_c:68},power:{percent:80}}};
const mock=`window.SP_REACT=React;window.DFL={staticClasses:{Title:"title"}};window.__state=${JSON.stringify(state)};window.__calls=[];var definePlugin=f=>f;var callable=n=>async(...args)=>{window.__calls.push([n,args]);const s=window.__state;if(n==="get_state")return structuredClone(s);if(n==="set_profile"){Object.assign(s.settings.profiles.default,args[1]);return {ok:true}}if(n==="set_section"){Object.assign(s.settings[args[0]],args[1]);return {ok:true}}if(n==="diagnose")return {ok:true,checks:[{key:"a",ok:true,text:"Ready"}]};return {ok:true}};`;
const browser=await chromium.launch({args:["--no-sandbox"],...(process.env.GFG_CHROMIUM?{executablePath:process.env.GFG_CHROMIUM}:{})});
try{
const page=await browser.newPage({viewport:{width:330,height:1200}});
const errors=[];page.on("pageerror",e=>errors.push(String(e)));
await page.setContent('<div id="r"></div>');
await page.addScriptTag({content:rb.outputFiles[0].text});
await page.addScriptTag({content:mock+"\n"+app.outputFiles[0].text.replace(/^var GFGPlugin = /,"window.__P = ")});
await page.evaluate(()=>window.__createRoot(document.getElementById("r")).render(window.__P.default().content));
await page.getByText("TDP GOVERNOR",{exact:true}).waitFor();
if(await page.locator(".lite-ring").count()!==6)throw Error("rings missing");
const color=await page.locator(".lite-ring circle").nth(1).getAttribute("stroke");
if(color!=="#52d64a")throw Error("wrong color "+color);
await page.getByRole("button",{name:"Battery",exact:true}).click();
await page.waitForFunction(()=>window.__state.settings.profiles.default.objective==="battery");
await page.getByRole("button",{name:"AUTO",exact:true}).click();
await page.getByRole("button",{name:"OFF",exact:true}).waitFor();
await page.getByRole("button",{name:"Governor ON",exact:true}).click();
await page.getByRole("button",{name:"Governor OFF",exact:true}).waitFor();
if(outDir)await page.locator("#r").screenshot({path:path.join(outDir,"lite-dash.png")});
await page.getByRole("button",{name:"Setup",exact:true}).click();
await page.getByRole("button",{name:"Diagnostics",exact:true}).click();
await page.getByText("OK · Ready",{exact:true}).waitFor();
if(outDir)await page.locator("#r").screenshot({path:path.join(outDir,"lite-setup.png")});
const ui=await page.locator("#r").innerText();
if(/Super Resolution|Kedavra Blade|Boost|Power Split|GPU Clock|Benchmark|Filters/i.test(ui))throw Error("removed UI");
if(errors.length)throw Error(errors.join("\n"));
console.log("Lite UI: FG, Governor, settings and green rings PASS");
}finally{await browser.close()}
