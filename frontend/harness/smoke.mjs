// Lite: one Dash, four modes, one HUD toggle and two rings.
// Usage: node frontend/harness/smoke.mjs [screenshot-dir]   (GFG_CHROMIUM: a Chromium binary)
import { build } from "esbuild";
import { chromium } from "playwright-core";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../.."), outDir = process.argv[2] || "";
const manifest = JSON.parse(fs.readFileSync(path.join(root,"plugin.json"),"utf8"));
const app = fs.readFileSync(path.join(root,"dist/index.js"),"utf8");
const rb = await build({ stdin: { contents: 'import * as React from "react"; import { createRoot } from "react-dom/client"; window.React = React; window.__createRoot = createRoot;', resolveDir: root }, bundle: true, format: "iife", write: false, define: { "process.env.NODE_ENV": '"production"' } });
const state={version:"4.1.0-Lite.5",mode:"autopilot",hud:true,gate:{state:"ready"},live:{mode:"autopilot",game:true,refresh:90,live:{fps:90,real:30,pace:1},engine:{state:"active",cap_fps:30},policy:{state:"confirmed"},governor:{tdp_w:8,ceiling_w:15},sensors:{temp_c:68},power:{percent:80}}};
const mock=`window.SP_REACT=React;window.DFL={staticClasses:{Title:"title"}};window.__state=${JSON.stringify(state)};window.__calls=[];const mockCallable=n=>async(...args)=>{window.__calls.push([n,args]);const s=window.__state;if(n==="get_state")return structuredClone(s);if(n==="set_mode"){s.mode=args[0];s.live.mode=args[0];s.live.engine.state=args[0]==="off"?"off":"active";return {ok:true}}if(n==="set_hud"){s.hud=args[0];return {ok:true}}if(n==="engine_install"){s.gate.state="reboot";return {ok:true}}if(n==="reboot"){s.gate.state="ready";return {ok:true}}throw Error("unexpected RPC "+n)};window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit={connect:(version,name)=>{window.__connected=name;return {_version:version,callable:(n)=>name===${JSON.stringify(manifest.name)}?mockCallable(n):async()=>{throw Error("Python KeyError: "+name)},toaster:{}}}};`;
const browser=await chromium.launch({args:["--no-sandbox"],...(process.env.GFG_CHROMIUM?{executablePath:process.env.GFG_CHROMIUM}:{})});
try{
const page=await browser.newPage({viewport:{width:330,height:900}});
const errors=[];page.on("pageerror",e=>errors.push(String(e)));
await page.setContent('<div id="r"></div><div id="icon"></div>');
await page.addScriptTag({content:rb.outputFiles[0].text});
await page.addScriptTag({content:mock});
await page.evaluate(async source=>{const url=URL.createObjectURL(new Blob([source],{type:"text/javascript"}));try{const mod=await import(url);const plugin=mod.default();window.__createRoot(document.getElementById("r")).render(plugin.content);window.__createRoot(document.getElementById("icon")).render(plugin.icon)}finally{URL.revokeObjectURL(url)}},app);
if(await page.evaluate(()=>window.__connected)!==manifest.name)throw Error("Decky RPC identity mismatch");
await page.locator("#icon img").waitFor();
await page.locator("#r header img").waitFor();
if(await page.locator("#icon img").getAttribute("src")!==await page.locator("#r header img").getAttribute("src"))throw Error("logo asset mismatch");
if(await page.locator("#r header img").evaluate(el=>getComputedStyle(el).maskImage)!=="none")throw Error("logo masked");
await page.waitForFunction(()=>[...document.querySelectorAll("#icon img,#r header img")].every(i=>i.complete&&i.naturalWidth>0));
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
await page.evaluate(()=>window.__state.gate={state:"failed",replace:true,error:"RuntimeError: Remove the Pro engine from Setup and reboot before installing Lite"});
await page.getByRole("button",{name:"Replace engine",exact:true}).click();
await page.getByRole("button",{name:"Reboot",exact:true}).click();
await page.getByRole("button",{name:"Quality",exact:true}).waitFor();
if(await controls().count()!==5)throw Error("setup controls remain");
if(errors.length)throw Error(errors.join("\n"));
console.log("PASS: one Dash, exactly four mode buttons, Off via active button, installation gate and only the HUD toggle");
}finally{await browser.close()}
