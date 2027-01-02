// GFG Extreme Lite: original 4.1.0 Dash, green accents, no secondary pages.
import { directSetting, setDirect, target } from "./direct.js";
import { css } from "./theme.js";
import { LOGO } from "./logo.js";
const R=window.SP_REACT,{useState,useEffect,useRef}=R;
const h=(t,p,...c)=>R.createElement(t,p,...c);
const rpc=Object.fromEntries(["get_state","set_mode","set_hud","engine_install","reboot"].map(n=>[n,callable(n)]));
const num = (v) => (typeof v === "number" && isFinite(v) ? v : null);
const fmt = (v, d = 0, unit = "") => (num(v) === null ? "—" : v.toFixed(d) + unit);

const Focusable = ({ onClick, className, children, style, label, active, disabled }) => {
  const F = window.DFL && window.DFL.Focusable;
  const action=disabled?undefined:onClick;
  const props={className,style,onClick:action,...(onClick?{role:"button",tabIndex:0,"aria-label":label,"aria-pressed":active,"aria-disabled":!!disabled}:{} )};
  if(F) return h(F,{...props,onActivate:action},children);
  return h("div",{...props,onKeyDown:e=>{if(action&&(e.key==="Enter"||e.key===" ")){e.preventDefault();action()}}},children);
};
const Tog = ({ on, onChange, disabled }) => h(Focusable, { className: "tog" + (on ? " on" : ""), label:"HUD",active:on,disabled,onClick: () => onChange(!on) });
const Row = ({ k, v, first, children }) => h("div", { className: "lrow" + (first ? " first" : "") }, k, children || h("span", { className: "v" }, v));
const Card = ({ title, children, cls }) => h("div", { className: "card" + (cls ? " " + cls : "") }, title ? h("div", { className: "sec" }, title) : null, children);

// ---------------------------------------------------------------- the ring (tap to resize, as in 2.x)
const LAYOUTS = ["side", "classic", "compact", "arc"];
const LAYOUT_KEY = "gfg3.ring";
function useLayout() {
  const [v, setV] = useState(() => { try { const s = window.localStorage.getItem(LAYOUT_KEY); if (LAYOUTS.includes(s)) return s; } catch (e) {} return "side"; });
  const next = () => setV((cur) => { const n = LAYOUTS[(LAYOUTS.indexOf(cur) + 1) % LAYOUTS.length]; try { window.localStorage.setItem(LAYOUT_KEY, n); } catch (e) {} return n; });
  return [v, next];
}
const Style = R.memo(() => h("style", null, css));
const Ring = R.memo(function Ring({ size, stroke, frac, label, sub }) {
  const r = (size - stroke) / 2 - 1, c = 2 * Math.PI * r, off = c * (1 - Math.max(0, Math.min(1, frac)));
  const big = size >= 170 ? 34 : size >= 120 ? 24 : size >= 100 ? 22 : 15;
  return h("div", { className: "ring", style: { width: size, height: size } },
    h("svg", { viewBox: `0 0 ${size} ${size}`, width: size, height: size },
      h("circle", { cx: size / 2, cy: size / 2, r, fill: "none", stroke: "#26262d", strokeWidth: stroke }),
      h("circle", { cx: size / 2, cy: size / 2, r, fill: "none", stroke: "var(--red)", strokeOpacity: 0.25, strokeWidth: stroke + 5, strokeLinecap: "round", strokeDasharray: c, strokeDashoffset: off }),
      h("circle", { className: "arcg", cx: size / 2, cy: size / 2, r, fill: "none", stroke: "var(--red)", strokeWidth: stroke, strokeLinecap: "round", strokeDasharray: c, strokeDashoffset: off })),
    h("div", { className: "n" }, h("img", { className: "wolfimg", src: LOGO, width: Math.round(size * 0.34), height: Math.round(size * 0.34) }),
      h("div", { className: "big", style: { fontSize: big } }, label), sub && size >= 100 ? h("div", { className: "sm", style: { fontSize: size >= 170 ? 9.5 : 8 } }, sub) : null));
});
const Arc = R.memo(function Arc({ frac, label, sub }) {
  const len = Math.PI * 83, off = len * (1 - Math.max(0, Math.min(1, frac)));
  return h("div", { className: "arc" },
    h("svg", { viewBox: "0 0 190 104", width: 190, height: 104 },
      h("path", { d: "M12 98 A83 83 0 0 1 178 98", fill: "none", stroke: "#26262d", strokeWidth: 9, strokeLinecap: "round" }),
      h("path", { className: "arcg", d: "M12 98 A83 83 0 0 1 178 98", fill: "none", stroke: "var(--red)", strokeWidth: 9, strokeLinecap: "round", strokeDasharray: len, strokeDashoffset: off, style: { filter: "drop-shadow(0 0 6px var(--arc-glow))" } })),
    h("div", { className: "n" }, h("img", { className: "wolfimg", src: LOGO, width: 34, height: 34 }),
      h("div", { className: "big", style: { fontSize: 28 } }, label), sub ? h("div", { className: "sm", style: { fontSize: 9 } }, sub) : null));
});

// Dash gauges: a small ring per reading, the number centred in it (the HUD's rule), unit
// under the number, name under the ring. The colour runs smoothly from green at the ideal
// through yellow to red when the reading is way off (user, 3.0.6); grey has no ideal.
const FAN_MAX = 7000;
const frac = (v, max) => (num(v) === null || !max ? 0 : v / max);
// 0 = at the ideal (or better), 1 = way off. `ideal` > `off` means higher is better.
const off = (v, ideal, offAt) => (num(v) === null ? null : Math.max(0, Math.min(1, (v - ideal) / (offAt - ideal))));
const tone = (t) => (t === null || t === undefined ? null : `hsl(${Math.round(130 - 126 * t)},85%,${Math.round(50 + 4 * Math.sin(Math.PI * t))}%)`);
const Mini = R.memo(function Mini({ frac: f, v, u, k, t }) {
  const size = 62, stroke = 5, r = (size - stroke) / 2 - 1, c = 2 * Math.PI * r, dash = c * (1 - Math.max(0, Math.min(1, f || 0)));
  const col = tone(t);
  return h("div", { className: "mini" },
    h("div", { className: "mring" },
      h("svg", { viewBox: `0 0 ${size} ${size}`, width: size, height: size },
        h("circle", { cx: size / 2, cy: size / 2, r, fill: "none", stroke: "#26262d", strokeWidth: stroke }),
        h("circle", { className: "mg", cx: size / 2, cy: size / 2, r, fill: "none", stroke: col || "#4a4a55", strokeWidth: stroke, strokeLinecap: "round", strokeDasharray: c, strokeDashoffset: dash })),
      h("div", { className: "mn" }, h("b", { style: { fontSize: String(v).length > 4 ? 12 : 14 } }, v), u ? h("i", null, u) : null)),
    h("span", null, k));
});

// ---------------------------------------------------------------- texts
const PHASES = ["MEASURE", "LOCK", "GUARD", "ADAPT"];
const phaseOf = (p) => ({ measure: "MEASURE", trial: "ADAPT", demote: "ADAPT", locked: "GUARD", fixed: "LOCK" }[p] || null);
const multText = (refresh, point, eng) => {
  if (eng && eng.state !== "active") return "OFF";
  if (!point) return eng && eng.multiplier > 1 ? "×" + eng.multiplier : "OFF";
  const m = refresh / point; return "×" + (Math.abs(m - Math.round(m)) < 0.01 ? Math.round(m) : m.toFixed(2).replace(/0$/, ""));
};
const heroLine = (live) => {
  const p = live.pilot || {};
  if (!live.game) return ["Waiting for a game", "GFG Extreme starts when a game draws frames."];
  if (live.policy && live.policy.state === "conflict") return ["Another tool owns the engine", "Close the other controller."];
  return [{ measure: "Measuring the game", trial: "Trying the next point up", demote: "Stepping down", locked: "Point locked and guarded.", fixed: "Fixed multiplier" }[p.phase] || "Starting", p.reason || ""];
};
const gameName = (app) => { try { const o = window.appStore && window.appStore.GetAppOverviewByAppID(app); return (o && o.display_name) || (app ? "App " + app : ""); } catch (e) { return ""; } };
const OBJ = { autopilot: ["Autopilot", "adapts · 12 W"], battery: ["Battery", "×3 · low watts"], balanced: ["Balanced", "best point"], quality: ["Quality", "real frames"] };

// Mode icons (user, 3.0.6): drawn, not emoji, so Steam's fonts cannot turn them into boxes.
const svg = (...c) => h("svg", { viewBox: "0 0 24 24", width: 16, height: 16, fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round" }, ...c);
const ICON = {
  autopilot: svg(h("path", { d: "M12 2.5l2.2 5.3 5.3 2.2-5.3 2.2L12 17.5l-2.2-5.3L4.5 10l5.3-2.2z", fill: "currentColor", stroke: "none" }), h("path", { d: "M18.5 15.5l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z", fill: "currentColor", stroke: "none" })),
  battery: svg(h("rect", { x: 2.5, y: 7, width: 17, height: 10, rx: 2.5 }), h("path", { d: "M21.5 10.5v3" }), h("rect", { x: 5, y: 9.5, width: 7, height: 5, rx: 1, fill: "currentColor", stroke: "none" })),
  balanced: svg(h("path", { d: "M12 4v16M7 20h10M5 7h14" }), h("path", { d: "M5 7l-2.5 6a2.5 2.5 0 0 0 5 0z M19 7l-2.5 6a2.5 2.5 0 0 0 5 0z" })),
  quality: svg(h("path", { d: "M6 3h12l3 6-9 12L3 9z" }), h("path", { d: "M3 9h18M9.5 3L12 21M14.5 3L12 21" })),
};

// Launch options never cross the Decky RPC boundary. Direct is explicitly
// per-title. Display activity comes from fresh compositor counters only.
function EclipseLink({s}) {
  const {id} = target(window);
  const [toggle, setToggle] = useState(null);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const guard = R.useRef(false);
  useEffect(() => {
    let alive = true;
    setToggle(null);
    setNote("");
    if (s.directReady && id)
      directSetting(window,id).then(value => { if(alive)setToggle({id,value}); });
    return () => { alive=false; };
  },[id,s.directReady]);
  const live=s.live||{}, eng=live.engine||{}, gov=live.governor||{};
  const ready=!!s.directReady && id && toggle?.id===id && toggle.value!==null;
  const on=!!(ready && toggle.value);
  const change=async()=>{
    if(guard.current || !ready || target(window).id!==id)return;
    guard.current=true;
    setBusy(true);
    try {
      const result=await setDirect(window,id,!on);
      if(target(window).id!==id)return;
      setToggle({id,value:await directSetting(window,id)});
      setNote(result==="skip" ? "Steam options unchanged. Check this game’s launch options." :
        (on?"Direct disabled for this game.":"Direct enabled for this game.")+
        (target(window).running?" Restart the game to apply.":""));
    } catch {setNote("Could not verify the Steam launch options.");}
    finally {guard.current=false;setBusy(false);}
  };
  if(!s.directReady && gov.implementation!=="flux")return null;
  const signal=eng.direct_signal==="matched"?"Matched":eng.direct_signal==="receiving"?"Checking":"Optical";
  return h(Card,{title:"ECLIPSE"},
    h(Row,{first:true,k:"Motion",v:signal}),
    gov.implementation==="flux"?h(Row,{k:"Flux",v:gov.flux?.state?.replaceAll("-"," ")||"idle"}):null,
    s.directReady?h(Row,{k:"Direct · offline",children:ready?
      h(Focusable,{className:"tog"+(on?" on":""),onClick:change,label:"Direct · offline",disabled:busy,active:on}):
      h("span",{className:"v"},id?"Unavailable":"Select game")}):null,
    s.directReady?h("div",{style:{fontSize:"11px",opacity:.78,lineHeight:1.35,paddingTop:"4px"}},
       note||(id?"App "+id+" · Offline games only. Never enable with anti-cheat.":"Open an offline game’s library page to set Direct.")):null);
}

function Dash({ s, act, busy }) {
  const [layout, next] = useLayout();
  const live = s.live || {}, eng = live.engine || {}, gov = live.governor || {}, sen = live.sensors || {};
  const mode=s.mode;
  const refresh = live.refresh || 90, fps = num((live.live || {}).fps), real = num((live.live || {}).real);
  const point = (live.pilot || {}).point || 0;
  const [head, body] = heroLine(live);
  const ph = phaseOf((live.pilot || {}).phase);
  const ring = layout === "arc" ? h(Arc, { frac: (fps || 0) / refresh, label: fmt(fps), sub: real !== null ? Math.round(real) + " REAL" : "" })
    : h(Ring, { ...({ side: { size: 112, stroke: 7 }, classic: { size: 176, stroke: 9 }, compact: { size: 128, stroke: 7 } }[layout]), frac: (fps || 0) / refresh, label: fmt(fps), sub: real !== null ? Math.round(real) + " REAL" : "" });
  const status = h("div", { className: "st" },
    h("h3", null, h("b", null, multText(refresh, point, eng)), point ? ` · ${point} FPS` : ""),
    h("p", null, head, h("br"), live.game ? `${s.title} · ${(OBJ[live.objective] || [live.objective])[0]}` : body),
    h("div", { className: "phase" }, PHASES.map((p) => h("span", { key: p, className: p === ph ? "on" : "" }, p))));
  const cap=num(sen.cpu_cap_khz), max=num(sen.cpu_max_khz);
  const cpuGhz=cap!==null&&max!==null&&cap<max?(cap/1e6).toFixed(1):null;
  const tdp=gov.tdp_w??gov.observed_tdp_w;
  const pace = num((live.live || {}).pace), hdr = !!(eng.transfer && eng.transfer !== "sdr");
  const short = !!(point && real !== null && real < 0.9 * point);
  return h("div", null,
    h("div", { className: "card hero" + (layout === "side" ? "" : " col") }, h(Focusable, { className: "herotap", label:"Change ring layout", onClick: next }, ring), status),
    h("div", { className: "minis" },
      // TDP: 12 W good, 9-10 W ideal (user, 3.0.3); 20 W is way off.
      h(Mini, { frac: frac(tdp, gov.ceiling_w || 15), v: fmt(tdp, 1), u: "W", k: "TDP", t: off(tdp, 10, 20) }),
      // APU: the Governor steps down from 90 C, 97 C is critical.
      h(Mini, { frac: frac(sen.temp_c, 100), v: fmt(sen.temp_c, 0), u: "°C", k: "APU", t: off(sen.temp_c, 70, 95) }),
      h(Mini, { frac: frac(pace, 1), v: pace === null ? "—" : (100 * pace).toFixed(1), u: "%", k: "PACE", t: off(pace === null ? null : 100 * pace, 99.5, 95) }),
      h(Mini, { frac: 1, v: eng.transfer?(hdr ? "HDR" : "SDR"):"—", k: "COLOR" }),
      h(Mini, { frac: frac(sen.cpu_top_core_pct, 100), v: fmt(sen.cpu_top_core_pct, 0), u: "%", k: "CPU TOP", t: off(sen.cpu_top_core_pct, 70, 100) }),
      // GPU: a busy GPU is the point of a low TDP; it is off only when the game misses its cap too.
      h(Mini, { frac: frac(sen.gpu_busy_pct, 100), v: fmt(sen.gpu_busy_pct, 0), u: "%", k: "GPU",
        t: num(sen.gpu_busy_pct) === null ? null : short ? off(sen.gpu_busy_pct, 80, 98) : 0.25 * off(sen.gpu_busy_pct, 90, 100) }),
      // CPU clock: read-only frequency ceiling; MAX means no restriction below hardware maximum.
      h(Mini, { frac: cap&&max ? cap/max : 0, v: cpuGhz || (cap&&max?"MAX":"—"), u: cpuGhz ? "GHz" : "", k: "CPU CLOCK", t: cap&&max?(cpuGhz?0:0.3):null }),
      h(Mini, { frac: frac(sen.fan_rpm, FAN_MAX), v: num(sen.fan_rpm) === null ? "—" : (sen.fan_rpm / 1000).toFixed(1), u: "k rpm", k: "FAN", t: off(sen.fan_rpm, 3500, 7000) })),
    h(Card, { title: "MODE" }, h("div", { className: "grid2" }, Object.entries(OBJ).map(([k, [name, sub]]) =>
      // A second tap on the selected mode turns generation off; any mode tap while off turns it back on.
      h(Focusable, { key: k, label:name, active:mode===k, disabled:busy, onClick: () => act("set_mode",mode===k?"off":k) },
        h("div", { className: "tile mode m-" + k + (mode===k ? " on" : "") },
        h("div", { className: "mico" }, ICON[k]), h("div", null, h("b", null, name),
        h("span", null, k === "autopilot" && mode==="autopilot" && live.objective && live.objective !== "autopilot" ? "now " + (OBJ[live.objective] || [live.objective])[0] : sub))))))),
    h(EclipseLink, {s}),
    h(Card,{cls:"hud-card"},h(Row,{k:"HUD",first:true},h(Tog,{on:s.hud===true,disabled:busy,onChange:v=>act("set_hud",v)}))));
}

function Gate({g,act,busy,version}) {
  const reboot=g.state==="reboot";
  const tiles=(a,b)=>h("div",{className:"steps"},h("div",{className:"st "+a},h("b",null,"1"),"Install"),h("div",{className:"st "+b},h("b",null,"2"),"Reboot"),h("div",{className:"st"},h("b",null,"3"),"Play"));
  const label=reboot?"Reboot now":g.replace?"Replace engine":g.state==="failed"?"Try again":g.update?"Update engine":"Install engine";
  return h("div",{className:"card hero col gate"},h("img",{className:"wolf",src:LOGO}),h("div",{className:"gh"},reboot?"Reboot to start the engine":g.replace?"Replace the KEDAVRA engine":"Install the KEDAVRA engine"),h("div",{className:"gp"},reboot?"Installed. Gamescope KEDAVRA starts with the next boot.":g.replace?"Replace the previous engine and reboot once.":"Install the generation-only engine, then reboot."),tiles(reboot?"done":"on",reboot?"on":""),h(Focusable,{className:"btn red",label,disabled:busy,onClick:()=>act(reboot?"reboot":"engine_install")},busy?"Applying…":label),g.error&&!g.error.includes("Remove the Pro engine from Setup")?h("div",{className:"note bad"},g.error):null,h("div",{className:"small"},"GFG Extreme " + version));
}
// Keep the panel unmounted when Decky allows it. Some versions also
// retain a mounted view across QAM transitions.
const useVisible = typeof api.useQuickAccessVisible === "function" ? api.useQuickAccessVisible : () => true;
function sameView(a,b) {
 if (Object.is(a,b)) return true;
 if (!a || !b || typeof a !== "object" || typeof b !== "object") return false;
 const keys=Object.keys(a);
 return keys.length===Object.keys(b).length && keys.every(k=>sameView(a[k],b[k]));
}
function Content(){
 const [s,setS]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 const lock=useRef(false),seq=useRef(0);
 const visible=useVisible();
 async function read(){
  const id=++seq.current;
  try {
   const next=await rpc.get_state(true);
   if(id!==seq.current)return;
   // Steam can publish the title after the first valid game snapshot.
   const view={...next,title:next.live?.game?gameName(next.live.app):""};
   setS(previous=>sameView(previous,view)?previous:view);
   setError("");
  } catch(e) { if(id===seq.current)setError(String(e?.message||e)); }
 }
 useEffect(()=>{
  if(!visible)return;
  let pending=false;
  async function poll(){
   if(pending||lock.current)return;
   pending=true;
   try { await read(); } finally { pending=false; }
  }
  poll();
  const timer=setInterval(poll,1000);
  return()=>{clearInterval(timer);seq.current++};
 },[visible]);
 async function act(name,...args){
  if(lock.current)return;lock.current=true;seq.current++;setBusy(true);setError("");
  try{const r=await rpc[name](...args);if(r?.ok===false)throw Error(r.error||"Operation failed");await read()}
  catch(e){await read();setError(String(e?.message||e))}
  finally{lock.current=false;setBusy(false)}
 }
 return h(Focusable,{className:"gfg"},h(Style),
  h("div",{className:"top"},h("div",{className:"brand"},h("img",{src:LOGO}),"GFG ·",h("b",null,"EXTREME")),h("div",{className:"chip"},h("i"),s?.live?.dock?"Dock":s?.device||"Steam Deck")),
  error?h("div",{className:"err",role:"alert"},error):null,
  !s?(error?h(Focusable,{className:"btn",label:"Retry",onClick:read},"Retry"):h("div",{className:"sub"},"Loading…")):s.gate?.state!=="ready"?h(Gate,{g:s.gate||{},act,busy,version:s.version}):h(Dash,{s,act,busy}));
}
const Icon=()=>h("img",{src:LOGO,width:20,height:20});
export default definePlugin(()=>({name:"GFG Extreme Lite",titleView:h("div",{className:window.DFL?.staticClasses?.Title},"GFG · EXTREME"),alwaysRender:false,content:h(Content),icon:h(Icon)}));
