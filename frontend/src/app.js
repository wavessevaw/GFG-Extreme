// GFG Eclipse · single presentation policy.
import { configure, target } from "./direct.js";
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
function Dash({ s, act, busy }) {
  const data = s.live || {}, eng = data.engine || {};
  const on = s.mode !== "off", label = on ? "Disable generation" : "Enable generation";
  // The backend acknowledges a mode change before the following sample.
  const live = !on && eng.state === "active" ? {} : data.live || {};
  const fps = num(live.fps), real = num(live.real), hz = num(data.refresh);
  const policy = data.policy || {};
  const fault = data.controller || (["error", "conflict", "outdated"].includes(policy.state) ? policy.message : null);
  const ring = h(Ring, { size: 176, stroke: 9, frac: hz ? (fps || 0) / hz : 0, label: fmt(fps),
    sub: live.paused ? "LAST FPS" : real === null ? "FPS" : fmt(real, 0, " REAL") });
  return h("div", { className: "card hero col dashboard" }, ring,
    h(Focusable, { className: on ? "btn" : "btn red", label, active: on, disabled: busy,
      onClick: () => act("set_mode", on ? "off" : "autopilot") }, label),
    fault ? h("div", { className: "err", role: "alert" }, fault) : null);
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
   setS(previous=>sameView(previous,next)?previous:next);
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
  try{
   const chosen=target(window);
   const r=await rpc[name](...args);
   if(r?.ok===false)throw Error(r.error||"Operation failed");
   if(name==="set_mode"){
    await configure(window,chosen,args[0]!=="off",s?.directReady,body=>{
      try{toaster?.toast?.({title:"Eclipse Direct",body,duration:5500})}catch{}
    });
   }
   await read();
  }
  catch(e){await read();setError(String(e?.message||e))}
  finally{lock.current=false;setBusy(false)}
 }
 return h(Focusable,{className:"gfg"},h(Style),
  error?h("div",{className:"err",role:"alert"},error):null,
  !s?(error?h(Focusable,{className:"btn",label:"Retry",onClick:read},"Retry"):h("div",{className:"sub"},"Loading…")):s.gate?.state!=="ready"?h(Gate,{g:s.gate||{},act,busy,version:s.version}):h(Dash,{s,act,busy}));
}
const Icon=()=>h("img",{src:LOGO,width:20,height:20});
export default definePlugin(()=>({name:"GFG Eclipse",titleView:h("div",{className:window.DFL?.staticClasses?.Title},"GFG · ECLIPSE"),alwaysRender:false,content:h(Content),icon:h(Icon)}));
