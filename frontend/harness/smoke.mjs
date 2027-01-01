// Eclipse · test the packaged Decky identity, RPCs and visible controls.
// Usage: node frontend/harness/smoke.mjs [screenshot-dir]   (GFG_CHROMIUM: a Chromium binary)
import { build } from "esbuild";
import { chromium } from "playwright-core";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../.."), outDir = process.argv[2] || "";
const pluginRoot = process.env.GFG_PACKAGE_ROOT || root;
const manifest = JSON.parse(fs.readFileSync(path.join(pluginRoot,"plugin.json"),"utf8"));
const app = fs.readFileSync(path.join(pluginRoot,"dist/index.js"),"utf8");
const rb = await build({ stdin: { contents: 'import * as React from "react"; import { createRoot } from "react-dom/client"; window.React = React; window.__createRoot = createRoot;', resolveDir: root }, bundle: true, format: "iife", write: false, define: { "process.env.NODE_ENV": '"production"' } });
const state = {
 directReady:true, version: "3.0.0", mode: "autopilot", device: "Steam Deck OLED", gate: {state: "ready"},
 live: {
  app: 12345, game: true, refresh: 90, policy: {state: "confirmed"},
  live: {fps: 90, real: 30, pace: 1, interpolating: true, extrapolating: false},
  engine: {state:"active", cap_fps:45, transfer:"sdr", input_source:"virtual", pulse_turns:38, pulse_joint_uses:7, motion_lock:3,
   motion_locks:11, pulse_lead_samples:0, projection_checks:0, projection_misses:0, motion_safety:0,
   input_retimed:9, input_braked:0, predict_project:0, predict_bridge:33, predict_settle:8}
 }
};
const mock=`window.SP_REACT=React;window.SteamUIStore={MainRunningAppID:12345};window.__options="MOD=1 gamemoderun %command% --test";
window.SteamClient={Apps:{
 RegisterForAppDetails(id,fn){queueMicrotask(()=>fn({unAppID:id,strLaunchOptions:window.__options}));return {unregister(){}}},
 SetAppLaunchOptions(id,text){if(id!==12345)throw Error("wrong title");window.__options=text}
}};window.DFL={staticClasses:{Title:"title"}};window.__state=${JSON.stringify(state)};window.__calls=[];window.__bindings=[];const mockCallable=n=>async(...args)=>{window.__calls.push([n,args]);const s=window.__state;if(n==="get_state"){
 const snapshot=structuredClone(s);
 if(window.__stall) await new Promise(resolve=>window.__unblock=resolve);
 return snapshot;
}if(n==="set_mode"){s.mode=args[0];s.live.mode=args[0];s.live.engine.state=args[0]==="off"?"off":"active";return {ok:true}}if(n==="engine_install"){s.gate.state="reboot";return {ok:true}}if(n==="reboot"){s.gate.state="ready";return {ok:true}}throw Error("unexpected RPC "+n)};window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit={connect:(version,name)=>{window.__connected=name;return {_version:version,useQuickAccessVisible:()=>{
 const [v,set]=React.useState(true);
 window.__show=set;
 return v;
},callable:(n)=>{__bindings.push(n);return name===${JSON.stringify(manifest.name)}?mockCallable(n):async()=>{throw Error("Python KeyError: "+name)}},toaster:{}}}};`;
if(JSON.parse(fs.readFileSync(path.join(pluginRoot,"package.json"),"utf8")).version!==state.version)throw Error("Eclipse version mismatch");
const browser=await chromium.launch({args:["--no-sandbox"],...(process.env.GFG_CHROMIUM?{executablePath:process.env.GFG_CHROMIUM}:{})});
try{
const page=await browser.newPage({viewport:{width:330,height:900}});
const errors=[];page.on("pageerror",e=>errors.push(String(e)));
await page.setContent('<!doctype html><div id="r"></div><div id="icon"></div>');
await page.addScriptTag({content:rb.outputFiles[0].text});
await page.addScriptTag({content:mock});
await page.evaluate(async source=>{const url=URL.createObjectURL(new Blob([source],{type:"text/javascript"}));try{const mod=await import(url);const plugin=mod.default();window.__createRoot(document.getElementById("r")).render(plugin.content);window.__createRoot(document.getElementById("icon")).render(plugin.icon)}finally{URL.revokeObjectURL(url)}},app);
if(await page.evaluate(()=>window.__connected)!==manifest.name)throw Error("Decky RPC identity mismatch");
page.setDefaultTimeout(7500);
await page.locator("#icon img").waitFor();
await page.locator("#r .wolfimg").waitFor();
if(await page.locator("#icon img").getAttribute("src")!==await page.locator("#r .wolfimg").getAttribute("src"))throw Error("logo asset mismatch");
if(await page.locator("#r .wolfimg").evaluate(el=>getComputedStyle(el).maskImage)!=="none")throw Error("logo masked");
await page.waitForFunction(()=>[...document.querySelectorAll("#icon img,#r .wolfimg")].every(i=>i.complete&&i.naturalWidth>0));
await page.getByRole("button",{name:"Disable generation",exact:true}).waitFor();
if(!await page.evaluate(()=>__bindings.sort().join(",")==="engine_install,get_state,reboot,set_mode"))throw Error("unexpected RPC bindings");
if (outDir) {
 await page.waitForTimeout(600);
 await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"initial.png")});
}
if (!process.env.GFG_REFERENCE) {
 const calls=()=>page.evaluate(()=>__calls.filter(c=>c[0]==="get_state").length);
 if(!await page.evaluate(()=>__calls.some(([n,args])=>n==="get_state"&&args[0]===true)))throw Error("panel missed compact request");
 const before=await calls();
 await page.evaluate(()=>{__show(false); __state.live.live.real=41;});
 await page.waitForTimeout(2150);
 if(await calls()!==before)throw Error("hidden panel polling");
 await page.evaluate(()=>{__show(true)});
 await page.waitForFunction(()=>document.querySelector(".ring .sm").textContent==="41 REAL");
 if(await calls()!==before+1)throw Error("missing or duplicate open refresh");
 // Hold a stale response across the next tick and a UI mutation.
 await page.evaluate(()=>{window.__stall=true});
 await page.waitForFunction(()=>!!window.__unblock);
 const pending=await calls();
 await page.waitForTimeout(1190);
 if(await calls()!==pending)throw Error("overlapping refreshes");
 await page.evaluate(()=>{window.__stall=false;__state.live.live.real=30});
 const off = page.getByRole("button",{name:"Enable generation",exact:true});
 await page.getByRole("button",{name:"Disable generation",exact:true}).click();
 await off.waitFor();
 await page.evaluate(()=>window.__unblock());
 await page.waitForTimeout(100);
 if(!await off.isVisible() || await page.locator("[aria-pressed=true]").count())throw Error("stale generation state");
 await off.press("Enter");
 await page.getByRole("button",{name:"Disable generation",exact:true}).waitFor();
}
if(!process.env.GFG_REFERENCE)
 await page.waitForFunction(()=>window.__options==="GFG_ECLIPSE_APP=12345 GFG_DIRECT=1 MOD=1 gamemoderun %command% --test");
const controls=()=>page.locator("#r button,[role=button],input,select,[role=switch],a");
if(await controls().count()!==1 || await page.locator(".tog,.mini").count())throw Error("unexpected controls");
if(await page.locator(".ring").count()!==1 || await page.locator(".ring svg").getAttribute("width")!=="176"
 )throw Error("classic ring required");
async function clean(){
 if(await controls().count()!==1 || await page.locator(".dashboard > *").count()!==2 ||
    await page.locator(".pulse,.phase,.top,.lrow,.sec,.tile,.st").count())throw Error("extra telemetry");
 if(await page.locator(".gfg").evaluate(el=>el.scrollWidth>el.clientWidth))throw Error("overflow");
}
for(const hz of [90,60,80]){
 await page.evaluate(hz=>{__state.live.refresh=hz;__state.live.live={fps:hz,real:30,pace:1,interpolating:true};},hz);
 await page.waitForFunction(hz=>document.querySelector(".ring .big").textContent===String(hz),hz);
 if(await page.locator(".ring .sm").textContent()!=="30 REAL")throw Error("measured base absent");
 await clean();
}
await page.evaluate(()=>{__state.live.live.paused=true;__state.live.engine.steam_ui=true;});
await page.locator(".ring .sm",{hasText:"LAST FPS"}).waitFor();
for(const width of [285,330]){
 await page.setViewportSize({width,height:800});
 await clean();
}
await page.evaluate(()=>{__state.live.live={};__state.live.engine.steam_ui=false;});
await page.locator(".ring .big",{hasText:"—"}).waitFor();
await page.evaluate(()=>{__state.live.controller="Engine error";});
await page.getByRole("alert",{name:""}).waitFor();
await page.evaluate(()=>{__state.live.controller=null});
await page.locator(".err").waitFor({state:"detached"});
for(const label of ["Disable generation","Enable generation","Disable generation"]){
 await page.getByRole("button",{name:label,exact:true}).click();
 await page.waitForFunction(m=>window.__state.mode===m,label.startsWith("Enable")?"autopilot":"off");
 if(!process.env.GFG_REFERENCE)
   await page.waitForFunction(on=>window.__options===(on?"GFG_ECLIPSE_APP=12345 GFG_DIRECT=1 ":"")+"MOD=1 gamemoderun %command% --test",label.startsWith("Enable"));
}
await page.getByRole("button",{name:"Enable generation",exact:true}).waitFor();
await clean();
if(outDir)await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"off.png")});
await page.evaluate(()=>window.__state.gate={state:"install",update:true,replace:false});
const upgrade=page.getByRole("button",{name:"Update engine",exact:true});
await upgrade.waitFor();
if(outDir)await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"upgrade.png")});
await upgrade.click();
await page.getByRole("button",{name:"Reboot now",exact:true}).click();
await page.getByRole("button",{name:"Enable generation",exact:true}).waitFor();
await page.evaluate(()=>window.__state.gate={state:"install",replace:true});
const replace=page.getByRole("button",{name:"Replace engine",exact:true});
await replace.waitFor();
if(outDir)await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"replace.png")});
await replace.click();
await page.getByRole("button",{name:"Reboot now",exact:true}).click();
await page.getByRole("button",{name:"Enable generation",exact:true}).waitFor();
if(await controls().count()!==1)throw Error("extra controls");
if(errors.length)throw Error(errors.join("\n"));
console.log("PASS Eclipse wolf ring, one switch, 60/80/90 Hz, paused, errors, polling, installer and replacement");
}finally{await browser.close()}
