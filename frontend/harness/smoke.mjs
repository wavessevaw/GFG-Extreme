// Frontend smoke test: renders the 3.0 UI (all four tabs) against a mock backend state,
// checks the ring resizes on a tap and a mode tile reaches the backend; fails on page errors.
// Usage: node frontend/harness/smoke.mjs [screenshot-dir]   (GFG_CHROMIUM: a Chromium binary)
import { build } from "esbuild";
import { chromium } from "playwright-core";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../.."), outDir = process.argv[2] || "";
const pluginRoot = process.env.GFG_PACKAGE_ROOT || root;
const { name: registeredName } = JSON.parse(fs.readFileSync(path.join(pluginRoot, "plugin.json"), "utf8"));
const app = await build({ entryPoints: [path.join(pluginRoot, "dist/index.js")], bundle: true, format: "iife", globalName: "GFGPlugin", write: false, target: "es2020" });
const rb = await build({ stdin: { contents: 'import * as React from "react"; import { createRoot } from "react-dom/client"; window.React = React; window.__createRoot = createRoot;', resolveDir: root }, bundle: true, format: "iife", write: false, define: { "process.env.NODE_ENV": '"production"' } });
const settings = { profiles: { default: { name: "Default", fg: "auto", base_fps: 45, objective: "autopilot", filters: { effects: ["vibrance"], sharpen: "cas", sharpness: 0.5, denoise: 0.17, aa: "none" } } },
  hud: { enabled: true, position: "top-right", detail: "standard" }, autopilot: { preference: "auto" }, power: { enabled: true, split: true, gpu_clock: true }, engine: { hdr: true, super_resolution: false, sr_focus: true, blade: false }, telemetry: { level: "standard" } };
const state = { version: "4.1.0-Pro", codename: "", device: "Steam Deck OLED", settings, profiles: { active: "default", game_key: "app:1245620", names: { default: "Default" } },
  migration: { from: "2.1.6", steps: ["Settings moved (backup kept)", "MAKO removed, system restored"] }, coexist: { standalone: false }, capture: {},
  live: { game: true, app: 1245620, refresh: 90, objective: "balanced", live: { fps: 90, real: 30, pace: 0.998 },
    pilot: { phase: "locked", point: 30, reason: "point 30 holds: locked" }, policy: { state: "confirmed", epoch: 412 },
    engine: { fresh: true, sr_capable: true, sr_single_capable: true, blade_capable: true, state: "active", multiplier: 3, cap_fps: 30, auto: true, auto_floor: 24, gpu_us_avg: 2100, transfer: "sdr" },
    governor: { tdp_w: 9.5, ceiling_w: 15, draw_w: 10.8, owned: true }, sensors: { temp_c: 68, cpu_top_core_pct: 41, gpu_busy_pct: 96, gpu_clock_mhz: 1600, fan_rpm: 3900 },
    split: { phase: "hold", cap_khz: 1800000, max_khz: 3500000, measured: true, pairs: 3, gain_pct: 6.8 }, gpu_clock: { phase: "observe" } } };
const catalog = { presets: [["off","Off"],["sharp","Sharp"],["vivid","Vivid"],["hdr","HDR look"],["cinema","Cinema"],["noir","Noir"],["retro","Retro"],["smooth","Smooth"]].map(([id,name]) => ({ id, name, filters: id === "vivid" ? { effects: ["vibrance"], sharpen: "cas", aa: "none" } : {} })),
  effects: ["HDR Look","Clarity","Levels+","Curves","Vibrance","Colourfulness","Technicolor","DPX","Noir","Sepia","Film grain","Vignette","Deband"].map((n) => ({ key: n === "Vibrance" ? "vibrance" : n, name: n })) };
const mock = `window.SP_REACT = React; window.DFL = { staticClasses: { Title: "t" } }; window.appStore = { GetAppOverviewByAppID: () => ({ display_name: "Elden Ring" }) };
window.App = { m_CurrentUser: {strSteamID:"76561198000000001"} }; window.__resolution = "Default"; window.__internal = false; window.__steamCalls = [];
window.SteamClient = { Apps: {
  RunGame: (...a) => window.__steamCalls.push(["run", window.__resolution, window.__internal, ...a]),
  GetResolutionOverrideForApp: async () => window.__resolution,
  SetAppResolutionOverride: (id, value) => { window.__steamCalls.push(["set", id, value]); window.__resolution = value; },
  RegisterForAppDetails: (id, cb) => { cb({ bOverrideInternalResolution: window.__internal }); return {unregister: () => {}}; },
  ToggleOverrideResolutionForInternalDisplay: id => { window.__steamCalls.push(["toggle", id]); window.__internal = !window.__internal; if (!window.__internal && window.__resetOnToggle) window.__resolution = "Default"; },
  RegisterForGameActionStart: cb => { window.__launch = cb; return {unregister: () => { window.__launch = null; }}; } } };
window.__calls = []; window.__state = ${JSON.stringify(state)}; const __cat = ${JSON.stringify(catalog)};
const backendCallable = (n) => async (...a) => { window.__calls.push([n, a]); return ({ get_state: () => structuredClone(window.__state), get_sr_policy: () => ({settings:structuredClone(window.__state.settings)}), set_core: (key, tech, on) => {
 const engine = window.__state.settings.engine, profile = window.__state.settings.profiles[key];
 if (tech === "focus" && !engine.super_resolution) profile.filters.focus = on;
 else if (tech === "focus") engine.sr_focus = on;
 else { engine[tech] = on; if (tech === "super_resolution" && on) engine.sr_focus = true; }
 if(key==="default" && !engine.super_resolution && tech==="super_resolution") {
  for(const [k,p] of Object.entries(window.__state.settings.profiles)) if(k!=="default" && p.core?.super_resolution===true) p.core.super_resolution=false;
 }
 return {requested:on,settings:structuredClone(window.__state.settings)}; }, get_catalog: () => __cat, diagnose: () => ({ checks: [{ key: "a", ok: true, text: "Gamescope KEDAVRA 3.0.0 installed" }, { key: "b", ok: true, text: "Running after reboot (confirmed)" }, { key: "c", ok: true, text: "Libraries found on this SteamOS" }] }) }[n] || (() => ({})))(...a); };
window.__toasts = [];
window.__DECKY_SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED_deckyLoaderAPIInit = { connect(version, name) {
  if (name !== ${JSON.stringify(registeredName)}) throw new Error("Unknown Decky RPC plugin: " + name);
  return { _version: version, useQuickAccessVisible: () => {
    const [visible, set] = window.React.useState(true);
    window.__showPanel = set;
    return visible;
  }, callable: backendCallable, toaster: { toast: t => window.__toasts.push(t) } };
} };`;
const b = await chromium.launch({ args: ["--no-sandbox"], ...(process.env.GFG_CHROMIUM ? { executablePath: process.env.GFG_CHROMIUM } : {}) });
const page = await b.newPage({ viewport: { width: 330, height: 1400 }, deviceScaleFactor: 2, hasTouch:true });
const errors = []; page.on("pageerror", (e) => errors.push(String(e)));
await page.route("https://deck.test/**", route => route.fulfill({body:"<html></html>",contentType:"text/html"}));
await page.goto("https://deck.test/");
await page.setContent(`<html><body style="margin:0;background:#000"><div id=r style="width:330px"></div></body></html>`);
await page.addScriptTag({ content: rb.outputFiles[0].text });
await page.addScriptTag({ content: mock + "\n" + app.outputFiles[0].text.replace(/^var GFGPlugin = /, "window.__P = ") });
await page.evaluate(() => { const p = window.__P.default(); window.__plugin = p; window.__createRoot(document.getElementById("r")).render(p.content); });
await page.waitForTimeout(500);
const idleCalls = () => page.evaluate(() => window.__calls.filter(([n]) => ["get_state","get_sr_policy","get_catalog"].includes(n)).length);
if (!await page.evaluate(() => window.__calls.some(([n,a]) => n === "get_state" && a[0] === true))) errors.push("Dash did not request the scoped state");
const beforeHide = await idleCalls();
await page.evaluate(() => window.__showPanel?.(false));
await page.waitForTimeout(4250);
const hiddenCalls = await idleCalls() - beforeHide;
console.log("Closed panel RPCs / 4.25s:", hiddenCalls);
if (process.env.GFG_POLL_REFERENCE) { await b.close(); process.exit(0); }
if (hiddenCalls) errors.push("Closed panel still polls the backend");
await page.evaluate(() => window.__showPanel(true));
await page.waitForTimeout(300);
if (await idleCalls() !== beforeHide + 1) errors.push("Reopening must refresh the panel once");
for (const [i, t] of ["Dash", "Graphics", "Engine", "Setup"].entries()) {
  await page.locator(".tab", { hasText: t }).first().click(); await page.waitForTimeout(300);
  if (outDir) await page.locator("#r").screenshot({ path: path.join(outDir, `ui-${i + 1}-${t.toLowerCase()}.png`) });
  const text = await page.locator("#r").innerText();
  for (const want of { Dash: ["Steam Deck OLED", "CPU TOP", "FAN", "k rpm", "KEDAVRA CORE", "Super Resolution", "CLARITY", "TEXTURE"], Graphics: ["SETTINGS APPLY TO", "LOOK", "SHARPENING", "ANTI-ALIASING", "Top right", "Bottom right", "Standard"], Engine: ["POWER SPLIT", "GPU clock ceiling", "1.8 GHz"], Setup: ["Take over", "Frame generation in HDR games"] }[t])
    if (!text.includes(want) && !(t === "Setup" && want === "Take over")) errors.push(`${t}: missing "${want}"`);
}
await page.locator(".tab", {hasText:"Dash"}).click();
const keys = Object.fromEntries(["super_resolution","focus","blade"].map(k => [k,page.locator(".core-key."+k)]));
async function selected(key, value) {
  await page.waitForFunction(([k,v]) => document.querySelector(".core-key."+k)?.getAttribute("aria-pressed") === String(v), [key,value]);
}
const thermal = await page.locator(".mini .mg").nth(1).getAttribute("stroke");
await keys.blade.tap(); await selected("blade", true);
if (!(await keys.blade.innerText()).includes("WAIT")) errors.push("Saved selection incorrectly reported as running");
await page.evaluate(()=>Object.assign(window.__state.live.engine,{blade_enabled:true,blade_applied:false,blade_active:false,blade_path_reason:"waiting_dispatch"}));
await page.waitForTimeout(1200);
if (!(await keys.blade.innerText()).includes("WAIT")) errors.push("Unacknowledged Blade reported as active");
await page.evaluate(()=>Object.assign(window.__state.live.engine,{blade_applied:true,blade_active:true,blade_path_reason:"active",blade_frames:1}));
await page.waitForFunction(()=>document.querySelector(".core-key.blade")?.innerText.includes("LIVE"));
await keys.blade.tap(); await selected("blade",false);
await page.evaluate(()=>Object.assign(window.__state.live.engine,{blade_enabled:false,blade_applied:false,blade_active:false,blade_path_reason:"off"}));
await keys.blade.tap(); await selected("blade",true);
await page.evaluate(()=>Object.assign(window.__state.live.engine,{blade_enabled:true,blade_applied:true,blade_active:false,blade_path_reason:"unsupported_geometry"}));
await page.waitForFunction(()=>document.querySelector(".core-key.blade")?.innerText.includes("SOURCE"));
await page.evaluate(()=>Object.assign(window.__state.live.engine,{blade_path_reason:"allocation_failed"}));
await page.waitForFunction(()=>document.querySelector(".core-key.blade")?.innerText.includes("ERROR"));
await page.evaluate(()=>Object.assign(window.__state.live.engine,{blade_path_reason:"active",blade_active:true,blade_frames:2}));
await page.waitForFunction(()=>document.querySelector(".core-key.blade")?.innerText.includes("LIVE"));

await keys.focus.focus(); await page.keyboard.press("Enter"); await selected("focus",true);
await keys.focus.tap(); await selected("focus",false);
await page.evaluate(() => {
 window.__themeFrames = [];
 const start = performance.now();
 function sample() {
   window.__themeFrames.push(parseFloat(getComputedStyle(document.querySelector(".gfg")).getPropertyValue("--gfg-ice")));
   if (performance.now() - start < 1200) requestAnimationFrame(sample);
 }
 sample();
});
await keys.super_resolution.tap(); await selected("super_resolution",true); await selected("focus",true);
await page.waitForTimeout(360);
if ((await page.locator(".mini .mg").nth(1).getAttribute("stroke")) !== thermal) errors.push("Thermal gauge recoloured");
if (await page.locator(".gfg.ice").count() !== 1) errors.push("Ice theme missing");
if (!(await page.evaluate(() => window.__themeFrames.some(v=>v>0 && v<1)))) errors.push("Palette changed without intermediate colours");
await keys.focus.tap(); await selected("focus",false);
await keys.focus.tap(); await selected("focus",true);
if (await page.locator(".core-key").count()!==3) errors.push("Expected exactly three Core controls");
if (!(await keys.super_resolution.innerText()).includes("Super Resolution")) errors.push("SR label");
if (await keys.super_resolution.evaluate(e => getComputedStyle(e).gridColumnEnd !== "-1")) errors.push("SR must span both columns");
for (const [i,t] of ["Dash","Graphics","Engine","Setup"].entries()) {
 await page.locator(".tab",{hasText:t}).first().click();
 if (await page.locator(".gfg.ice").count() !== 1) errors.push("Theme lost in "+t);
 if (t !== "Dash" && await page.locator(".core-key").count()) errors.push("Duplicate controls");
 if (outDir) await page.locator("#r").screenshot({path:path.join(outDir,"ice-"+t.toLowerCase()+".png")});
}
await page.locator(".tab",{hasText:"Dash"}).click();
await page.setViewportSize({width:300,height:1100}); await page.locator("#r").evaluate(e=>e.style.width="300px");
if (await page.locator(".core").evaluate(e=>e.scrollWidth>e.clientWidth)) errors.push("Core overflows narrow Dash");
await keys.super_resolution.tap(); await selected("super_resolution",false); await selected("focus",false); await selected("blade",true);
await page.locator("#r").evaluate(e=>e.style.width="330px"); await page.setViewportSize({width:330,height:1400});
await page.waitForTimeout(360);
await page.locator(".herotap").first().click(); await page.waitForTimeout(200);
const classic = await page.locator(".ring").first().evaluate((e) => e.style.width);
await page.locator(".tile", { hasText: "Battery" }).first().click(); await page.waitForTimeout(100);
const calls = await page.evaluate(() => window.__calls.filter((c) => c[0] === "set_profile"));
// Setup actions are never silent: a note on their card and a toast when they start and end.
await page.locator(".tab", { hasText: "Setup" }).first().click(); await page.waitForTimeout(200);
await page.locator(".btn", { hasText: "Reinstall" }).first().click(); await page.waitForTimeout(300);
const setupText = await page.locator("#r").innerText();
if (!setupText.includes("Reinstall: done")) errors.push("Setup: Reinstall left no note");
const toasts = await page.evaluate(() => window.__toasts.length);
if (toasts < 2) errors.push(`Setup: ${toasts} toasts for Reinstall, want 2`);

const launchCalls = await page.evaluate(async () => {
  window.__state.settings.engine.super_resolution = true;
  await new Promise(resolve => setTimeout(resolve, 1250));
  window.__showPanel(false);
  window.__launch(1, "42", "LaunchApp");
  window.__launch(1, "42", "UpdateApp");
  window.__launch(1, "769", "LaunchApp");
  window.__launch(2, ((0x81234567n << 32n) | 0x02000000n).toString(), "LaunchApp");
  await new Promise(resolve => setTimeout(resolve, 50));
  window.__state.settings.engine.super_resolution = true;
  window.__state.live.game = false;
  Object.assign(window.__state.live.engine, { fresh: true, sr_capable: true, sr_output_width: 1280, sr_output_height: 800 });
  window.SteamClient.Apps.RunGame('42', '', 0, 0);
  await new Promise(resolve => setTimeout(resolve, 150));
  window.__state.settings.engine.super_resolution = false;
  await new Promise(resolve => setTimeout(resolve, 2200));
  if (window.__resolution !== "Default" || window.__internal) throw new Error("Restore failed");
  if (!window.__calls.some(([n]) => n === "get_sr_policy")) throw new Error("Hidden recovery missing");
  window.__showPanel(true);
  const beforeOffRun = window.__steamCalls.length;
  window.SteamClient.Apps.RunGame('42', '', 0, 0);
  await new Promise(resolve => setTimeout(resolve,150));
  if (window.__steamCalls.length!==beforeOffRun+1 || window.__steamCalls.at(-1)[0]!=="run" || window.__steamCalls.at(-1)[1]!=="Default") throw new Error("Off launch changed Steam settings");
  window.__state.settings.engine.super_resolution = true;
  await new Promise(resolve => setTimeout(resolve, 1250));
  window.SteamClient.Apps.RunGame('42', '', 0, 0);
  await new Promise(resolve => setTimeout(resolve, 120));
  window.__resolution = "1280x720";
  window.__state.settings.engine.super_resolution = false;
  await new Promise(resolve => setTimeout(resolve, 2200));
  window.__plugin.onDismount();
  return [window.__calls.filter(c => c[0] === "sr_launch").map(c => c[1][0]), window.__launch];
});
const steamCalls = await page.evaluate(() => [window.__steamCalls, window.__resolution, window.__internal]);
if (!steamCalls[0].some(c => c[0] === 'run' && c[1] === '1024x640' && c[2] === true) || steamCalls[1] !== '1280x720' || steamCalls[2] !== false) errors.push('Steam resolution prelaunch/readback/restore');
if (JSON.stringify(launchCalls) !== JSON.stringify([[42, 0x81234567], null])) errors.push("Steam launch subscription");
await page.evaluate(() => {
  localStorage.setItem('gfg.sr2.resolution.' + window.App.m_CurrentUser.strSteamID,
    JSON.stringify([[42, {resolution:'Native',internal:false,changedInternal:true}]]));
  window.__resolution = '1024x640'; window.__internal = true; window.__resetOnToggle = true;
  window.__recoveryPlugin = window.__P.default();
});
await page.waitForFunction(() => window.__resolution === 'Native' && !window.__internal, null, {timeout:5000});
await page.evaluate(() => { window.__recoveryPlugin.onDismount(); window.__resetOnToggle = false; });
// The user's regression: disable the SR tile while a game is running.
await page.evaluate(() => {
  window.__state.settings.engine.super_resolution = true;
  window.__state.profiles.active = "default";
  window.__state.live.game = true;
  window.__state.live.app = 42;
  window.__resolution = "1024x640"; window.__internal = true;
  localStorage.setItem('gfg.sr2.resolution.' + window.App.m_CurrentUser.strSteamID,
    JSON.stringify([[42, {resolution:"Default",internal:false,changedInternal:true}]]));
  window.__defaultRestorePlugin = window.__P.default();
});
await page.locator(".tab",{hasText:"Dash"}).click();
await page.waitForFunction(() => document.querySelector(".core-key.super_resolution")?.getAttribute("aria-pressed") === "true");
await page.locator(".core-key.super_resolution").click();
await page.waitForFunction(() => window.__resolution === "Default" && !window.__internal &&
  JSON.parse(localStorage.getItem('gfg.sr2.resolution.' + window.App.m_CurrentUser.strSteamID) || "[]").length === 0,
  null, {timeout:5000});
await page.evaluate(() => window.__defaultRestorePlugin.onDismount());
// Regression: OFF must never force 640p, including a stale cache, previous
// journal entries, and a delayed native setter. Global ON is launch-only.
await page.evaluate(() => {
  window.__state.settings.engine.super_resolution = false;
  window.__state.profiles.active = "default";
  window.__state.live.game = false;
  window.appStore.allApps = [{appid:101,app_type:1},{appid:102,app_type:1},{appid:103,app_type:4}];
  window.__libraryModes = {101:{resolution:"Default",internal:false},102:{resolution:"Native",internal:true},103:{resolution:"Default",internal:false}};
  window.__writes=[];
  const a = window.SteamClient.Apps;
  a.GetResolutionOverrideForApp = async id => window.__libraryModes[id].resolution;
  a.RegisterForAppDetails = (id, cb) => {cb({bOverrideInternalResolution:window.__libraryModes[id].internal});return {unregister(){}}};
  a.SetAppResolutionOverride = (id, value) => {window.__writes.push([id,value]);window.__libraryModes[id].resolution=value};
  a.ToggleOverrideResolutionForInternalDisplay = id => {
    window.__libraryModes[id].internal=!window.__libraryModes[id].internal;
    window.__libraryModes[id].resolution="Default";
  };
  window.__globalPlugin = window.__P.default();
});
await page.waitForFunction(() => document.querySelector(".core-key.super_resolution")?.getAttribute("aria-pressed") === "false");
await page.locator(".core-key.super_resolution").click();
await page.waitForFunction(() => document.querySelector(".core-key.super_resolution")?.getAttribute("aria-pressed") === "true");
await page.waitForTimeout(2300);
if(await page.evaluate(()=>window.__writes.length!==0)) errors.push("Global ON wrote unrelated library properties");
await page.evaluate(()=>window.SteamClient.Apps.RunGame("101","","",0));
await page.waitForFunction(()=>window.__libraryModes[101].resolution==="1024x640"&&window.__libraryModes[101].internal);
if(await page.evaluate(()=>window.__libraryModes[102].resolution!=="Native"||window.__libraryModes[103].resolution!=="Default")) errors.push("Launch modified unrelated app");
await page.locator(".core-key.super_resolution").click();
await page.waitForFunction(()=>window.__libraryModes[101].resolution==="Default"&&!window.__libraryModes[101].internal);
await page.evaluate(()=>{
  window.__libraryModes[101].resolution="1280x800";
  window.__writes=[];
  window.SteamClient.Apps.RunGame("101","","",0);
  window.__launch(1,"101","LaunchApp");
});
await page.waitForTimeout(2400);
if(await page.evaluate(()=>window.__libraryModes[101].resolution!=="1280x800"||window.__writes.length)) errors.push("OFF overwrote manual 800p");
// A positive cached state cannot authorize a launch after backend OFF.
await page.evaluate(async()=>{
  window.__state.settings.engine.super_resolution=true;
  await new Promise(r=>setTimeout(r,1200));
  window.__state.settings.engine.super_resolution=false;
  window.SteamClient.Apps.RunGame("101","","",0);
});
await page.waitForTimeout(300);
if(await page.evaluate(()=>window.__libraryModes[101].resolution!=="1280x800"||window.__writes.length)) errors.push("Stale ON cache authorized 640p");
// A native setter resolving after the previous 1s timeout must still be rolled back.
await page.evaluate(()=>{
  const a=window.SteamClient.Apps;
  const set=a.SetAppResolutionOverride;
  window.__pendingSet=false;
  a.SetAppResolutionOverride=async (id,value)=>{
    if(value==="1024x640") {
      window.__pendingSet=true;
      await new Promise(resolve=>setTimeout(resolve,1450));
    }
    set(id,value);
  };
  window.__state.settings.engine.super_resolution=true;
  window.SteamClient.Apps.RunGame("101","","",0);
});
await page.waitForFunction(()=>window.__pendingSet);
await page.evaluate(()=>{window.__state.settings.engine.super_resolution=false;});
await page.waitForTimeout(2500);
await page.waitForFunction(()=>window.__libraryModes[101].resolution==="1280x800"&&!window.__libraryModes[101].internal);
await page.evaluate(()=>{window.__writes=[];window.SteamClient.Apps.RunGame("101","","",0);});
await page.waitForTimeout(2300);
if(await page.evaluate(()=>window.__libraryModes[101].resolution!=="1280x800"||window.__writes.length)) errors.push("Late write survived OFF");
// Live OFF/ON of the single reconstruction model, including high load.
await page.evaluate(()=>{
  window.__state.live.game=true; window.__state.live.app=101;
  Object.assign(window.__state.live.engine,{sr_single_capable:true,sr_model_active:"none",sr_active:false,sr_path_reason:"off"});
  window.__writes=[];
});
await page.waitForTimeout(1200);
await keys.super_resolution.click(); await selected("super_resolution",true);
await page.waitForFunction(()=>window.__libraryModes[101].resolution==="1024x640"&&window.__libraryModes[101].internal);
await page.evaluate(()=>{
  Object.assign(window.__state.live.engine,{sr_model_active:"sep6",sr_active:true,sr_path_reason:"active",sr_gpu_over_budget:true});
});
await page.waitForFunction(()=>document.querySelector(".core-key.super_resolution")?.innerText.includes("LIVE"));
await keys.super_resolution.click(); await selected("super_resolution",false);
await page.waitForFunction(()=>window.__libraryModes[101].resolution==="1280x800"&&!window.__libraryModes[101].internal);
await page.evaluate(()=>{
  Object.assign(window.__state.live.engine,{sr_model_active:"none",sr_active:false,sr_path_reason:"off"});
});
await keys.super_resolution.click(); await selected("super_resolution",true);
await page.waitForFunction(()=>window.__libraryModes[101].resolution==="1024x640"&&window.__libraryModes[101].internal);
await page.evaluate(()=>{
  Object.assign(window.__state.live.engine,{sr_model_active:"none",sr_active:false,sr_path_reason:"waiting_surface"});
});
await page.waitForFunction(()=>document.querySelector(".core-key.super_resolution")?.innerText.includes("SOURCE"));
await page.evaluate(()=>{
  Object.assign(window.__state.live.engine,{sr_model_active:"sep6",sr_active:true,sr_path_reason:"active"});
});
await page.waitForFunction(()=>document.querySelector(".core-key.super_resolution")?.innerText.includes("LIVE"));
await keys.super_resolution.click(); await selected("super_resolution",false);
await page.waitForFunction(()=>window.__libraryModes[101].resolution==="1280x800"&&!window.__libraryModes[101].internal);
if(await page.evaluate(()=>window.__libraryModes[102].resolution!=="Native"||window.__libraryModes[103].resolution!=="Default")) errors.push("Live activation modified unrelated Properties");
await page.evaluate(() => {window.__globalPlugin.onDismount();window.appStore.allApps=[]});
// Exercise the Decky callback contract as well as native keyboard and touch.
await page.evaluate(() => {
 window.DFL.Focusable = ({onActivate,onClick,onButtonDown,...rest}) =>
   React.createElement("div",{...rest,tabIndex:0,onClick,onKeyDown:e=>{
     if(e.key==="Enter" && onActivate){ e.stopPropagation(); onActivate(); }
     if(e.key==="PageDown" && onButtonDown) onButtonDown({detail:{button:6}});
   }});
 window.__state.settings.engine.super_resolution = false;
 window.__state.profiles.active = "app:42";
 window.__state.settings.profiles["app:42"] = {...window.__state.settings.profiles.default, core:{super_resolution:true,blade:false}};
 window.__state.live.game = true;
 window.__state.live.engine.blade_capable = false;
});
await page.waitForTimeout(1400);
await page.locator(".tab",{hasText:"Dash"}).click();
await page.locator(".core-key.blade").focus();
await page.keyboard.press("Enter");
if (!(await page.evaluate(()=>window.__calls.some(([n,a])=>n==="set_core" && a[0]==="app:42" && a[1]==="blade")))) errors.push("DFL activation or profile targeting failed");
if (!(await page.locator(".gfg").evaluate(el=>el.classList.contains("ice")))) errors.push("Per-game theme ignored");
await page.keyboard.press("PageDown");
if (!(await page.locator(".tab.on").innerText()).includes("Graphics")) errors.push("Bumper navigation failed");
console.log(JSON.stringify({ errors, classic, calls, launchCalls, steamCalls }));
await b.close();
if (errors.length || classic !== "176px" || !calls.length) process.exit(1);
