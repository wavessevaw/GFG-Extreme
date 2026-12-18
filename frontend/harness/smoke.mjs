// Lite: one Dash, four modes, one HUD toggle and two rings.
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
const state={version:"4.1.1-Lite",mode:"autopilot",device:"Steam Deck OLED",hud:true,gate:{state:"ready"},live:{mode:"autopilot",game:true,refresh:90,live:{fps:90,real:30,pace:1},engine:{state:"active",cap_fps:30},policy:{state:"confirmed"},governor:{tdp_w:8,ceiling_w:15},sensors:{temp_c:68,cpu_top_core_pct:62,gpu_busy_pct:87,cpu_cap_khz:3500000,cpu_max_khz:3500000,fan_rpm:3500},power:{percent:80}}};
const mock=`window.SP_REACT=React;window.DFL={staticClasses:{Title:"title"}};window.__state=${JSON.stringify(state)};window.__calls=[];const mockCallable=n=>async(...args)=>{window.__calls.push([n,args]);const s=window.__state;if(n==="get_state"){
 const snapshot=structuredClone(s);
 if(window.__stall) await new Promise(resolve=>window.__unblock=resolve);
 return snapshot;
}if(n==="set_mode"){s.mode=args[0];s.live.mode=args[0];s.live.engine.state=args[0]==="off"?"off":"active";return {ok:true}}if(n==="set_hud"){s.hud=args[0];return {ok:true}}if(n==="engine_install"){s.gate.state="reboot";return {ok:true}}if(n==="reboot"){s.gate.state="ready";return {ok:true}}throw Error("unexpected RPC "+n)};window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit={connect:(version,name)=>{window.__connected=name;return {_version:version,useQuickAccessVisible:()=>{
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
await page.getByRole("button",{name:"Quality",exact:true}).waitFor();
if (outDir) {
 await page.waitForTimeout(600);
 await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"initial.png")});
}
if (!process.env.GFG_REFERENCE) {
 const calls=()=>page.evaluate(()=>__calls.filter(c=>c[0]==="get_state").length);
 if(!await page.evaluate(()=>__calls.some(([n,args])=>n==="get_state"&&args[0]===true)))throw Error("panel missed compact request");
 const before=await calls();
 await page.evaluate(()=>{__show(false); __state.live.sensors.temp_c=71;});
 await page.waitForTimeout(2150);
 if(await calls()!==before)throw Error("hidden panel polling");
 await page.evaluate(()=>{__show(true)});
 await page.waitForFunction(()=>document.querySelectorAll(".mini .mn b")[1].textContent==="71");
 if(await calls()!==before+1)throw Error("missing or duplicate open refresh");
 // Hold a stale response across the next tick and a UI mutation.
 await page.evaluate(()=>{window.__stall=true});
 await page.waitForFunction(()=>!!window.__unblock);
 const pending=await calls();
 await page.waitForTimeout(1190);
 if(await calls()!==pending)throw Error("overlapping refreshes");
 await page.evaluate(()=>{window.__stall=false;__state.live.sensors.temp_c=68});
 await page.getByRole("button",{name:"HUD",exact:true}).click();
 await page.waitForFunction(()=>!document.querySelector(".tog.on"));
 await page.evaluate(()=>window.__unblock());
 await page.waitForTimeout(100);
 if(await page.locator(".tog.on").count())throw Error("stale HUD state");
 await page.getByRole("button",{name:"HUD",exact:true}).click();
 await page.locator(".tog.on").waitFor();
}
const controls=()=>page.locator("#r button,[role=button],input,select,[role=switch],a");
if(await controls().count()!==6)throw Error("unexpected controls");
if(await page.locator(".mini").count()!==8)throw Error("eight original mini rings required");
if((await page.locator(".mini>span").allTextContents()).join(",")!=="TDP,APU,PACE,COLOR,CPU TOP,GPU,CPU CLOCK,FAN")throw Error("original gauge order changed");
if(await page.locator(".ring").count()!==1)throw Error("original hero ring missing");
if(await page.locator(".gfg").evaluate(el=>getComputedStyle(el).getPropertyValue("--accent-rgb").replace(/\s/g,""))!=="82,214,74")throw Error("wrong accent");
if(await page.locator(".tile.mode .mico svg").count()!==4)throw Error("original mode icons missing");
if(await page.locator(".tabs,.core,.core-key").count())throw Error("removed UI remains");
const hero=page.getByRole("button",{name:"Change ring layout"});
for(const width of ["176px","128px"]){await hero.click();await page.waitForFunction(w=>document.querySelector(".ring")?.style.width===w,width);}
await hero.click();await page.locator(".arc").waitFor();await hero.click();await page.waitForFunction(()=>document.querySelector(".ring")?.style.width==="112px");
for(const [label,mode] of [["Quality","quality"],["Balanced","balanced"],["Battery","battery"],["Autopilot","autopilot"]]){
 const button=page.getByRole("button",{name:label,exact:true});
 await button.click();await page.waitForFunction(m=>window.__state.mode===m,mode);await page.waitForFunction(m=>!!document.querySelector(".tile.m-"+m+".on"),mode);
 await button.click();await page.waitForFunction(()=>window.__state.mode==="off");await page.waitForFunction(()=>!document.querySelector(".tile.mode.on"));
}
const hud=page.getByRole("button",{name:"HUD",exact:true});
await hud.click();await page.waitForFunction(()=>window.__state.hud===false);await page.waitForFunction(()=>!document.querySelector(".tog.on"));
await hud.click();await page.waitForFunction(()=>window.__state.hud===true);await page.locator(".tog.on").waitFor();
if(outDir){
 await page.waitForTimeout(600);
 fs.writeFileSync(path.join(outDir,"dashboard.html"),await page.locator("#r").innerHTML());
}
if(outDir)await page.locator("#r").screenshot({animations:"disabled",path:path.join(outDir,"lite-dash.png")});
await page.evaluate(()=>window.__state.gate={state:"failed",replace:true,error:"RuntimeError: Remove the Pro engine from Setup and reboot before installing Lite"});
await page.getByRole("button",{name:"Replace engine",exact:true}).click();
await page.getByRole("button",{name:"Reboot now",exact:true}).click();
await page.getByRole("button",{name:"Quality",exact:true}).waitFor();
if(await controls().count()!==6)throw Error("extra controls");
if(errors.length)throw Error(errors.join("\n"));
console.log("PASS: original Dash hero, four ring layouts, eight gauges, four original mode tiles, green theme, HUD and replacement gate");
}finally{await browser.close()}
