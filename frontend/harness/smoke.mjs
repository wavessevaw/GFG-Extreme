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
 version: "3.0.0-interp.2", mode: "autopilot", device: "Steam Deck OLED", gate: {state: "ready"},
 live: {
  app: 12345, game: true, refresh: 90, policy: {state: "confirmed"},
  live: {fps: 90, real: 30, pace: 1, interpolating: true, extrapolating: false},
  engine: {state:"active", cap_fps:45, transfer:"sdr", input_source:"virtual", pulse_turns:38, pulse_joint_uses:7, motion_lock:3,
   motion_locks:11, pulse_lead_samples:0, projection_checks:0, projection_misses:0, motion_safety:0,
   input_retimed:9, input_braked:0, predict_project:0, predict_bridge:33, predict_settle:8}
 }
};
const mock=`window.SP_REACT=React;window.DFL={staticClasses:{Title:"title"}};window.__state=${JSON.stringify(state)};window.__calls=[];window.__bindings=[];const mockCallable=n=>async(...args)=>{window.__calls.push([n,args]);const s=window.__state;if(n==="get_state"){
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
await page.locator("#r .brand img").waitFor();
if(await page.locator("#icon img").getAttribute("src")!==await page.locator("#r .brand img").getAttribute("src"))throw Error("logo asset mismatch");
if(await page.locator("#r .brand img").evaluate(el=>getComputedStyle(el).maskImage)!=="none")throw Error("logo masked");
await page.waitForFunction(()=>[...document.querySelectorAll("#icon img,#r .brand img")].every(i=>i.complete&&i.naturalWidth>0));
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
 if(!await off.isVisible() || await page.locator(".tile.on").count())throw Error("stale generation state");
 await off.press("Enter");
 await page.getByRole("button",{name:"Disable generation",exact:true}).waitFor();
}
const controls=()=>page.locator("#r button,[role=button],input,select,[role=switch],a");
if(await controls().count()!==1 || await page.locator(".tog,.mini").count())throw Error("unexpected controls");
if(await page.locator(".ring").count()!==1 || await page.locator(".ring svg").getAttribute("width")!=="176"
 || await page.locator(".tile.mode.on .mico svg").count()!==1)throw Error("classic ring and mode tile required");
if(await page.locator(".tile.mode").evaluate(el=>el.clientHeight<38 || el.clientHeight>62))throw Error("mode tile height");
if(await page.locator(".ring .big").textContent()!=="90")throw Error("measured output missing");
const hasCap = cap => page.locator(".hero .st p", {hasText:"Base cap " + cap}).count();
if(!await hasCap(45) || await page.locator(".ring .sm").textContent()!=="30 REAL")throw Error("cap confused with source rate");
const pulse=async()=>(await page.locator(".pulse .v").allTextContents()).join("/");
if(await page.locator(".pulse .sec").textContent()!=="KEDAVRA PULSE 3.0" ||
   await pulse()!=="Connected/3 ticks/38/7/9")throw Error("Pulse 3.0 feedback");
if(await page.locator(".phase .on").textContent()!=="INTERPOLATION ONLY")throw Error("OLED pair mode");
if(await page.locator(".gfg").evaluate(el=>el.scrollWidth>el.clientWidth))throw Error("content overflow");
// Wait for each update using the normal once-per-second panel poll.
const update = fn => page.evaluate(fn);
await update(()=>{__state.live.engine.motion_lock=4;__state.live.engine.continuum_slots=22;});
await page.getByText("4 ticks",{exact:true}).waitFor({timeout:5000});
if(await pulse()!=="Connected/4 ticks/38/7/22/9" || !(await page.locator(".pulse").getByText("Continuum shifts").count()))
 throw Error("missing per-session timing diagnostic");
await update(()=>{
 delete __state.live.engine.continuum_slots;
 __state.device="Steam Deck LCD";
 __state.live.refresh=60;
 __state.live.engine.cap_fps=30;
 __state.live.engine.motion_lock=0;
 __state.live.live={fps:60,real:30,pace:1,interpolating:true,extrapolating:false};
});
await page.waitForFunction(()=>document.querySelector(".ring .big").textContent==="60");
const pairOnly = async () => await page.locator(".phase .on").textContent()==="INTERPOLATION ONLY" &&
  await page.locator(".phase span").count()===1 && await page.locator(".pulse").count()===1;
if(!await hasCap(30) || await page.locator(".ring .sm").textContent()!=="30 REAL" || !await pairOnly())
 throw Error("LCD 30 to 60 must use real pairs only");
await update(()=>{
 __state.device="Steam Deck OLED";
 __state.live.live={fps:60,real:20,pace:1,interpolating:true,extrapolating:false};
});
await page.locator(".ring .sm",{hasText:"20 REAL"}).waitFor();
if(!await hasCap(30) || !await pairOnly())throw Error("OLED 20 to 60 must retain the 30 FPS ceiling");
await update(()=>{
 __state.live.live={fps:40,real:16,pace:2/3,interpolating:true,extrapolating:false};
});
await page.locator(".ring .big",{hasText:"40"}).waitFor();
if(!await pairOnly() || !await page.locator(".hero .st p",{hasText:"66.7% PACE"}).count())
 throw Error("60 Hz repeated frames inflated the meter");
await update(()=>{__state.live.live.extrapolating=true;});
await page.locator(".phase .on",{hasText:"EXTRAPOLATION"}).waitFor();
if(await page.locator(".phase .on").count()!==2)throw Error("60 Hz unexpected projection hidden");
await update(()=>{
 __state.device="Steam Deck OLED";
 __state.live.refresh=80;
 __state.live.engine.cap_fps=40;
 __state.live.engine.motion_lock=0;
 __state.live.live={fps:80,real:40,pace:1,interpolating:true,extrapolating:false};
});
await page.locator(".st h3",{hasText:"80 Hz"}).waitFor();
if(!await hasCap(40) || await page.locator(".ring .big").textContent()!=="80" || await page.locator(".ring .sm").textContent()!=="40 REAL" ||
   await pulse()!=="Connected/Idle/38/7/9")throw Error("OLED 40 to 80");
if(outDir)await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"oled80.png")});
await update(()=>{
 __state.live.refresh=90;
 __state.live.engine.cap_fps=45;
 __state.live.engine.motion_lock=1;
 __state.live.live={fps:85,real:41,paused:true,pace:.998,interpolating:true,extrapolating:false};
 __state.live.engine.steam_ui=true;
 __state.live.engine.pulse_turns=49;
 window.appStore={GetAppOverviewByAppID:()=>({display_name:"A game with a very long title".repeat(12)})};
});
await page.locator(".ring .sm",{hasText:"LAST FPS"}).waitFor();
if(!await hasCap(45))throw Error("missing last cap");
if(await page.locator(".phase .on").allTextContents().then(x=>x.join("/"))!=="INTERPOLATION ONLY")throw Error("phase stuck on despite inactive interval");
if(await pulse()!=="Connected/1 tick/49/7/9" || !await page.locator(".pulse").getByText("Motion Lock (last)").count()
 || !await page.locator(".pulse").getByText("Controller (last)",{exact:false}).count())throw Error("overlay counter reset");
for (const width of [285,330]){
 await page.setViewportSize({width,height:800});
 if(await page.locator(".gfg").evaluate(el=>el.scrollWidth>el.clientWidth))throw Error("long game title overflow");
}
if(outDir)await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"paused.png")});
await update(()=>{
 __state.live.live={fps:null,real:null,pace:null};
 __state.live.engine.input_source="off";
});
await page.locator(".st h3",{hasText:"Steam menu"}).waitFor();
if(await hasCap(45))throw Error("stale cap in Steam UI");
if(await page.locator(".phase .on").count() || await page.locator(".ring .big").textContent()!=="—")throw Error("stale overlay output");
if(await pulse()!=="Steam menu/—/49/7/9")throw Error("stale overlay lock");
await update(()=>{
 __state.live.engine.steam_ui=false;
 __state.live.engine.input_source="denied";
 window.appStore=null;
});
await page.locator(".pulse .v",{hasText:"No access"}).waitFor();
if(await page.locator(".phase .on").count() || await page.locator(".ring .big").textContent()!=="—")throw Error("stale output");
await update(()=>{
 __state.live.engine.input_source="virtual";
 delete __state.live.engine.pulse_joint_uses;
 delete __state.live.engine.motion_lock;
 __state.live.engine.pulse_turns=0;
 __state.live.engine.input_retimed=__state.live.engine.input_braked=0;
});
await page.locator(".pulse .v",{hasText:"Connected"}).waitFor();
if(await pulse()!=="Connected/—/0/0")throw Error("missing lock or no correction yet");
for(const label of ["Disable generation","Enable generation","Disable generation"]){
 await page.getByRole("button",{name:label,exact:true}).click();
 await page.waitForFunction(m=>window.__state.mode===m,label.startsWith("Enable")?"autopilot":"off");
}
await page.getByRole("button",{name:"Enable generation",exact:true}).waitFor();
if(await pulse()!=="Off/—/—/—")throw Error("stale Pulse status when off");
if(await hasCap(45))throw Error("stale cap when off");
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
console.log("PASS Eclipse classic ring, single control, 60/80/90 Hz real pairs, per-interval phases, Pulse 3.0, Continuum, Motion Lock, overlay, polling and replacement gate");
}finally{await browser.close()}
