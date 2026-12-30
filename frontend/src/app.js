// GFG Eclipse · single presentation policy.
import { css } from "./theme.js";
import { LOGO } from "./logo.js";
const R=window.SP_REACT,{useState,useEffect,useRef}=R;
const h=(t,p,...c)=>R.createElement(t,p,...c);
const rpc=Object.fromEntries(["get_state","set_mode","engine_install","reboot"].map(n=>[n,callable(n)]));
const num = (v) => (typeof v === "number" && isFinite(v) ? v : null);
const fmt = (v, d = 0, unit = "") => (num(v) === null ? "—" : v.toFixed(d) + unit);

const Focusable = ({ onClick, className, children, style, label, active, disabled }) => {
  const F = window.DFL && window.DFL.Focusable;
  const action=disabled?undefined:onClick;
  const props={className,style,onClick:action,...(onClick?{role:"button",tabIndex:0,"aria-label":label,"aria-pressed":active,"aria-disabled":!!disabled}:{} )};
  if(F) return h(F,{...props,onActivate:action},children);
  return h("div",{...props,onKeyDown:e=>{if(action&&(e.key==="Enter"||e.key===" ")){e.preventDefault();action()}}},children);
};
const Row = ({ k, v, first, children }) => h("div", { className: "lrow" + (first ? " first" : "") }, k, children || h("span", { className: "v" }, v));
const Card = ({ title, children, cls }) => h("div", { className: "card" + (cls ? " " + cls : "") }, title ? h("div", { className: "sec" }, title) : null, children);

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
const gameName = (app) => { try { const o = window.appStore && window.appStore.GetAppOverviewByAppID(app); return (o && o.display_name) || (app ? "App " + app : ""); } catch (e) { return ""; } };
const svg = (...c) => h("svg", { viewBox: "0 0 24 24", width: 16, height: 16, fill: "none", stroke: "currentColor", strokeWidth: 2, strokeLinecap: "round", strokeLinejoin: "round" }, ...c);
const autopilotIcon = svg(h("path", { d: "M12 2.5l2.2 5.3 5.3 2.2-5.3 2.2L12 17.5l-2.2-5.3L4.5 10l5.3-2.2z", fill: "currentColor", stroke: "none" }), h("path", { d: "M18.5 15.5l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z", fill: "currentColor", stroke: "none" }));

// Neither matched pairs nor requests for a late camera sample confirm
// a timing correction. Motion Lock is the current turn's delay in ticks.
function Pulse({ eng, paused, on, game }) {
  const available = game && on;
  const status = !on ? "Off" : !game ? "Idle" : eng.steam_ui && !paused ? "Steam menu" : ({
    virtual: "Connected", gamepad: "Connected", denied: "No access",
    ambiguous: "Multiple pads", unavailable: "No pad", off: "Idle"
  })[eng.input_source] || "—";
  const retimed = num(eng.input_retimed), braked = num(eng.input_braked);
  const corrections = retimed === null || braked === null ? null : retimed + braked;
  const lock = !available || (eng.steam_ui && !paused) ? "—"
    : eng.motion_lock === 0 ? "Idle" : eng.motion_lock === 1 ? "1 tick" : eng.motion_lock === 2 ? "2 ticks" : "—";
  return h(Card, { title: "KEDAVRA PULSE 3.0", cls: "pulse" },
    h(Row, { k: available && paused ? "Controller (last)" : "Controller", v: status, first: true }),
    h(Row, { k: available && paused ? "Motion Lock (last)" : "Motion Lock", v: lock }),
    h(Row, { k: "Matched pairs", v: available ? fmt(eng.pulse_turns) : "—" }),
    num(eng.pulse_joint_uses) !== null && h(Row, { k: "Intent adjustments", v: available ? fmt(eng.pulse_joint_uses) : "—" }),
    h(Row, { k: "Timing corrections", v: available ? fmt(corrections) : "—" }));
}

function Dash({ s, act, busy }) {
  const data = s.live || {}, eng = data.engine || {};
  const on = s.mode !== "off", label = on ? "Disable generation" : "Enable generation";
  // The backend acknowledges a mode change before the following sample.
  const live = !on && eng.state === "active" ? {} : data.live || {};
  const fps = num(live.fps), real = num(live.real), hz = num(data.refresh), pace = num(live.pace);
  const policy = data.policy || {};
  const fault = data.controller || (["error", "conflict", "outdated"].includes(policy.state) ? policy.message : null);
  const active = on && data.game && eng.state === "active" && !fault && policy.state === "confirmed";
  const status = !on ? "Disabled" : fault ? "Unavailable" : !data.game ? "Waiting for a game"
    : live.paused ? "Last sample" : eng.steam_ui ? "Steam menu" : !active ? "Starting" : eng.predict_cooldown ? "Recovering" : "Active";
  const ring = h(Ring, { size: 176, stroke: 9, frac: hz ? (fps || 0) / hz : 0, label: fmt(fps),
    sub: live.paused ? "LAST FPS" : real === null ? "FPS" : fmt(real, 0, " REAL") });
  // Show the engine's ceiling, separate from the measured source rate.
  const cap = on && policy.state === "confirmed" && !fault && (live.paused || (!eng.steam_ui && active))
    && Number.isInteger(eng.cap_fps) && eng.cap_fps > 0 && eng.cap_fps < hz ? eng.cap_fps : null;
  const details = [live.paused && real !== null && fmt(real, 0, " real FPS"),
    cap !== null && "Base cap " + fmt(cap),
    pace !== null && fmt(pace * 100, 1, "% PACE"),
    !eng.steam_ui && eng.transfer && (eng.transfer === "sdr" ? "SDR" : "HDR")].filter(Boolean).join(" · ");
  // The backend computes these per sample. A lifetime projection counter
  // would incorrectly light up extrapolation for the rest of the session.
  // Show the 60 Hz policy without masking a real projection if a mismatched
  // engine ever reports one. Highlight the chip only on actual interpolation.
  const pairOnly = hz === 60 && !live.extrapolating;
  const phases = pairOnly ? [["INTERPOLATION ONLY", live.interpolating]]
    : [["INTERPOLATION", live.interpolating], ["EXTRAPOLATION", live.extrapolating]];
  return h("div", null,
    h("div", { className: "card hero col" }, ring,
      h("div", { className: "st" },
        h("h3", null, h("b", null, status), data.game && hz ? " · " + fmt(hz, 0, " Hz") : null),
        data.game && s.title ? h("p", { className: "game" }, s.title) : null,
        data.game && details ? h("p", null, details) : null,
        h("div", { className: "phase" }, phases.map(([name, used]) => h("span", {
          key: name, className: on && data.game && !fault && used ? "on" : "" }, name))))),
    fault ? h("div", { className: "err", role: "alert" }, fault) : null,
    h(Card, { title: "MODE" }, h("div", { className: "grid1" },
      h(Focusable, { label, active: on, disabled: busy, onClick: () => act("set_mode", on ? "off" : "autopilot") },
        h("div", { className: "tile mode m-autopilot" + (on ? " on" : "") },
          h("div", { className: "mico" }, autopilotIcon),
          h("div", null, h("b", null, "Eclipse"), h("span", null, label)))))),
    // Previous session totals would suggest that Pulse is steering a
    // real-pair-only output. Restore the original card on a refresh switch.
    !pairOnly && h(Pulse, { eng, paused: live.paused, on, game: data.game }));
}

function Gate({g,act,busy,version}) {
  const reboot=g.state==="reboot", update=g.update && !g.replace;
  const tiles=(a,b)=>h("div",{className:"steps"},h("div",{className:"st "+a},h("b",null,"1"),"Install"),h("div",{className:"st "+b},h("b",null,"2"),"Reboot"),h("div",{className:"st"},h("b",null,"3"),"Play"));
  const label=reboot?"Reboot now":g.replace?"Replace engine":g.state==="failed"?"Try again":g.update?"Update engine":"Install engine";
  return h("div",{className:"card hero col gate"},h("img",{className:"wolf",src:LOGO}),h("div",{className:"gh"},reboot?"Reboot to start the engine":g.replace?"Replace the KEDAVRA engine":update?"Update the KEDAVRA engine":"Install the KEDAVRA engine"),h("div",{className:"gp"},reboot?"Installed. Gamescope KEDAVRA starts with the next boot.":g.replace?"Replace the previous engine and reboot once.":update?"Update the engine, then reboot to start Eclipse "+version+".":"Install the generation-only engine, then reboot."),tiles(reboot?"done":"on",reboot?"on":""),h(Focusable,{className:"btn red",label,disabled:busy,onClick:()=>act(reboot?"reboot":"engine_install")},busy?"Applying…":label),g.error?h("div",{className:"note bad"},g.error):null,h("div",{className:"small"},"GFG Eclipse " + version));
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
  h("div",{className:"top"},h("div",{className:"brand"},h("img",{src:LOGO}),"GFG ·",h("b",null,"ECLIPSE")),h("div",{className:"chip"},h("i"),s?.live?.dock?"Dock":s?.device||"Steam Deck")),
  error?h("div",{className:"err",role:"alert"},error):null,
  !s?(error?h(Focusable,{className:"btn",label:"Retry",onClick:read},"Retry"):h("div",{className:"sub"},"Loading…")):s.gate?.state!=="ready"?h(Gate,{g:s.gate||{},act,busy,version:s.version}):h(Dash,{s,act,busy}));
}
const Icon=()=>h("img",{src:LOGO,width:20,height:20});
export default definePlugin(()=>({name:"GFG Eclipse",titleView:h("div",{className:window.DFL?.staticClasses?.Title},"GFG · ECLIPSE"),alwaysRender:false,content:h(Content),icon:h(Icon)}));
