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
const state={version:"1.0.0-eclipse.1",input_assist:true,mode:"autopilot",device:"Steam Deck OLED",hud:true,gate:{state:"ready"},live:{mode:"autopilot",objective:"autopilot",app:12345,pilot:{point:30,phase:"locked"},game:true,refresh:90,live:{fps:90,real:30,pace:1},engine:{state:"active",transfer:"sdr",cap_fps:30,input_assist:true,input_source:"virtual",input_confidence:85,input_retimed:7,input_braked:2},policy:{state:"confirmed"},governor:{tdp_w:8,ceiling_w:15},sensors:{temp_c:68,cpu_top_core_pct:62,gpu_busy_pct:87,cpu_cap_khz:3500000,cpu_max_khz:3500000,fan_rpm:3500},power:{percent:80}}};
const mock=`window.SP_REACT=React;window.DFL={staticClasses:{Title:"title"}};window.__state=${JSON.stringify(state)};window.__calls=[];const mockCallable=n=>async(...args)=>{window.__calls.push([n,args]);const s=window.__state;if(n==="get_state"){
 const snapshot=structuredClone(s);
 if(window.__stall) await new Promise(resolve=>window.__unblock=resolve);
 return snapshot;
}if(n==="set_mode"){s.mode=args[0];s.live.mode=args[0];s.live.engine.state=args[0]==="off"?"off":"active";return {ok:true}}if(n==="set_hud"){s.hud=args[0];return {ok:true}}if(n==="set_input_assist"){s.input_assist=args[0];s.live.engine.input_assist=args[0];return {ok:true}}if(n==="engine_install"){s.gate.state="reboot";return {ok:true}}if(n==="reboot"){s.gate.state="ready";return {ok:true}}throw Error("unexpected RPC "+n)};window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit={connect:(version,name)=>{window.__connected=name;return {_version:version,useQuickAccessVisible:()=>{
 const [v,set]=React.useState(true);
 window.__show=set;
 return v;
},callable:(n)=>name===${JSON.stringify(manifest.name)}?mockCallable(n):async()=>{throw Error("Python KeyError: "+name)},toaster:{}}}};`;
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
await page.locator("#r .brand img").waitFor();
if(await page.locator("#icon img").getAttribute("src")!==await page.locator("#r .brand img").getAttribute("src"))throw Error("logo asset mismatch");
if(await page.locator("#r .brand img").evaluate(el=>getComputedStyle(el).maskImage)!=="none")throw Error("logo masked");
await page.waitForFunction(()=>[...document.querySelectorAll("#icon img,#r .brand img")].every(i=>i.complete&&i.naturalWidth>0));
await page.getByRole("button",{name:"Disable generation",exact:true}).waitFor();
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
 await page.waitForFunction(()=>document.querySelector(".native b").textContent==="41");
 if(await calls()!==before+1)throw Error("missing or duplicate open refresh");
 // Hold a stale response across the next tick and a UI mutation.
 await page.evaluate(()=>{window.__stall=true});
 await page.waitForFunction(()=>!!window.__unblock);
 const pending=await calls();
 await page.waitForTimeout(1190);
 if(await calls()!==pending)throw Error("overlapping refreshes");
 await page.evaluate(()=>{window.__stall=false;__state.live.live.real=30});
 await page.getByRole("button",{name:"HUD",exact:true}).click();
 await page.waitForFunction(()=>!document.querySelector(".tog.on[aria-label=HUD]"));
 await page.evaluate(()=>window.__unblock());
 await page.waitForTimeout(100);
 if(await page.locator(".tog.on[aria-label=HUD]").count())throw Error("stale HUD state");
 await page.getByRole("button",{name:"HUD",exact:true}).click();
 await page.locator(".tog.on[aria-label=HUD]").waitFor();
}
const controls=()=>page.locator("#r button,[role=button],input,select,[role=switch],a");
if(await controls().count()!==3)throw Error("unexpected controls");
if(await page.locator(".ring").count()!==1 || await page.locator(".mini,.tile").count())throw Error("single output ring required");
if(await page.locator(".ring .big").textContent()!=="90")throw Error("measured output missing");
if(await page.locator(".gfg").evaluate(el=>el.scrollWidth>el.clientWidth))throw Error("content overflow");
for(const label of ["Disable generation","Enable generation","Disable generation"]){
 await page.getByRole("button",{name:label,exact:true}).click();
 await page.waitForFunction(m=>window.__state.mode===m,label.startsWith("Enable")?"autopilot":"off");
}
const assist=page.getByRole("button",{name:"Input Assist",exact:true});
if(await page.locator(".assist-status").textContent()!=="Tracking · 9")throw Error("pad feedback");
await assist.click();
await page.waitForFunction(()=>window.__state.input_assist===false && document.querySelector(".assist-status").textContent==="Off");
await assist.click();
await page.waitForFunction(()=>window.__state.input_assist===true);
if(!await page.evaluate(()=>__state.hud && __state.mode==="off"))throw Error("assist changed an unrelated control");
const hud=page.getByRole("button",{name:"HUD",exact:true});
await hud.click();await page.waitForFunction(()=>window.__state.hud===false);await page.waitForFunction(()=>!document.querySelector(".tog.on[aria-label=HUD]"));
await hud.click();await page.waitForFunction(()=>window.__state.hud===true);await page.locator(".tog.on[aria-label=HUD]").waitFor();
if(outDir){
 await page.waitForTimeout(600);
 fs.writeFileSync(path.join(outDir,"dashboard.html"),await page.locator("#r").innerHTML());
}
if(outDir)await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"lite-dash.png")});
await page.evaluate(()=>window.__state.gate={state:"failed",replace:true,error:"RuntimeError: Remove the Pro engine from Setup and reboot before installing Lite"});
await page.getByRole("button",{name:"Replace engine",exact:true}).click();
await page.getByRole("button",{name:"Reboot now",exact:true}).click();
await page.getByRole("button",{name:"Enable generation",exact:true}).waitFor();
if(await controls().count()!==3)throw Error("extra controls");
if(errors.length)throw Error(errors.join("\n"));
console.log("PASS: Eclipse ring, native FPS, activation, HUD, input assist and replacement gate");
}finally{await browser.close()}
