// Lite: one Dash, four modes, one HUD toggle and two rings.
// Usage: node frontend/harness/smoke.mjs [screenshot-dir]   (GFG_CHROMIUM: a Chromium binary)
import { build } from "esbuild";
import { chromium } from "playwright-core";
import path from "node:path";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../.."), outDir = process.argv[2] || "";
const app = await build({ entryPoints: [path.join(root, "frontend/src/app.js")], bundle: true, format: "iife", globalName: "GFGPlugin", write: false, target: "es2020" });
const rb = await build({ stdin: { contents: 'import * as React from "react"; import { createRoot } from "react-dom/client"; window.React = React; window.__createRoot = createRoot;', resolveDir: root }, bundle: true, format: "iife", write: false, define: { "process.env.NODE_ENV": '"production"' } });
const state={version:"4.1.0-Lite.2",mode:"autopilot",hud:true,gate:{state:"ready"},live:{mode:"autopilot",game:true,refresh:90,live:{fps:90,real:30,pace:1},engine:{state:"active",cap_fps:30},policy:{state:"confirmed"},governor:{tdp_w:8,ceiling_w:15},sensors:{temp_c:68},power:{percent:80}}};
const mock=`window.SP_REACT=React;window.DFL={staticClasses:{Title:"title"}};window.__state=${JSON.stringify(state)};window.__calls=[];var definePlugin=f=>f;var callable=n=>async(...args)=>{window.__calls.push([n,args]);const s=window.__state;if(n==="get_state")return structuredClone(s);if(n==="set_mode"){s.mode=args[0];s.live.mode=args[0];s.live.engine.state=args[0]==="off"?"off":"active";return {ok:true}}if(n==="set_hud"){s.hud=args[0];return {ok:true}}if(n==="engine_install"){s.gate.state="reboot";return {ok:true}}if(n==="reboot"){s.gate.state="ready";return {ok:true}}throw Error("unexpected RPC "+n)};`;
const browser=await chromium.launch({args:["--no-sandbox"],...(process.env.GFG_CHROMIUM?{executablePath:process.env.GFG_CHROMIUM}:{})});
try{
const page=await browser.newPage({viewport:{width:330,height:900}});
const errors=[];page.on("pageerror",e=>errors.push(String(e)));
await page.setContent('<div id="r"></div>');
await page.addScriptTag({content:rb.outputFiles[0].text});
await page.addScriptTag({content:mock+"\n"+app.outputFiles[0].text.replace(/^var GFGPlugin = /,"window.__P = ")});
await page.evaluate(()=>window.__createRoot(document.getElementById("r")).render(window.__P.default().content));
await page.getByRole("button",{name:"Quality",exact:true}).waitFor();
const controls=()=>page.locator("#r button,[role=button],input,select,[role=switch],a");
if(await controls().count()!==5)throw Error("unexpected control count");
if(await page.locator(".lite-ring").count()!==2)throw Error("rings missing");
if(await page.locator(".lite-ring circle").nth(1).getAttribute("stroke")!=="#52d64a")throw Error("wrong color");
for(const [label,mode] of [["Quality","quality"],["Balance","balanced"],["Battery","battery"],["Autopilot","autopilot"]]){
 const button=page.getByRole("button",{name:label,exact:true});
 await button.click();await page.waitForFunction(([m])=>window.__state.mode===m,[mode]);await page.waitForFunction(label=>[...document.querySelectorAll("button")].some(b=>b.textContent===label&&b.getAttribute("aria-pressed")==="true"),label);
 await button.click();await page.waitForFunction(()=>window.__state.mode==="off");
 await page.waitForFunction(()=>![...document.querySelectorAll("button[aria-pressed=true]")].find(b=>!b.textContent.startsWith("HUD")));
 if(await controls().count()!==5)throw Error("unexpected control");
}
await page.getByRole("button",{name:"HUD ON",exact:true}).click();
await page.getByRole("button",{name:"HUD OFF",exact:true}).waitFor();
await page.getByRole("button",{name:"HUD OFF",exact:true}).click();
await page.getByRole("button",{name:"HUD ON",exact:true}).waitFor();
if(await page.locator(".lite-ring-label").allTextContents().then(x=>x.join(",")!=="FPS,TDP"))throw Error("wrong ring labels");
if(outDir)await page.locator("#r").screenshot({path:path.join(outDir,"lite-dash.png")});
await page.evaluate(()=>window.__state.gate.state="install");
await page.getByRole("button",{name:"Install engine",exact:true}).click();
await page.getByRole("button",{name:"Reboot",exact:true}).click();
await page.getByRole("button",{name:"Quality",exact:true}).waitFor();
if(await controls().count()!==5)throw Error("setup controls remain");
if(errors.length)throw Error(errors.join("\n"));
console.log("PASS: one Dash, exactly four mode buttons, Off via active button, installation gate and only the HUD toggle");
}finally{await browser.close()}
