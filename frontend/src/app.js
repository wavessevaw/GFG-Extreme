// GFG Eclipse · single presentation policy.
import { css } from "./theme.js";
import { LOGO } from "./logo.js";
const R=window.SP_REACT,{useState,useEffect,useRef}=R;
const h=(t,p,...c)=>R.createElement(t,p,...c);
const rpc=Object.fromEntries(["get_state","set_mode","set_hud","set_input_assist","engine_install","reboot"].map(n=>[n,callable(n)]));
const num = (v) => (typeof v === "number" && isFinite(v) ? v : null);
const fmt = (v, d = 0, unit = "") => (num(v) === null ? "—" : v.toFixed(d) + unit);

const Focusable = ({ onClick, className, children, style, label, active, disabled }) => {
  const F = window.DFL && window.DFL.Focusable;
  const action=disabled?undefined:onClick;
  const props={className,style,onClick:action,...(onClick?{role:"button",tabIndex:0,"aria-label":label,"aria-pressed":active,"aria-disabled":!!disabled}:{} )};
  if(F) return h(F,{...props,onActivate:action},children);
  return h("div",{...props,onKeyDown:e=>{if(action&&(e.key==="Enter"||e.key===" ")){e.preventDefault();action()}}},children);
};
const Tog = ({ on, onChange, disabled, label="HUD" }) => h(Focusable, { className: "tog" + (on ? " on" : ""), label,active:on,disabled,onClick: () => onChange(!on) });
const Style = R.memo(() => h("style", null, css));
const Ring = R.memo(function Ring({fps, refresh, paused}) {
  const arc = Math.max(0,Math.min(1,(fps||0)/(refresh||90)));
  return h("div",{className:"ring"},
    h("svg",{viewBox:"0 0 200 200","aria-hidden":true},
      h("defs",null,h("linearGradient",{id:"eclipse-arc",x1:"0",x2:"1",y1:"1",y2:"0"},
        h("stop",{offset:"0%",stopColor:"#8250fc"}),h("stop",{offset:"56%",stopColor:"#b58bff"}),
        h("stop",{offset:"100%",stopColor:"#ead6ff"}))),
      h("circle",{cx:100,cy:100,r:88,stroke:"#382d50",strokeWidth:7,fill:"none"}),
      h("circle",{cx:100,cy:100,r:88,stroke:"url(#eclipse-arc)",fill:"none",strokeWidth:7,strokeLinecap:"round",
        transform:"rotate(-90 100 100)",pathLength:100,strokeDasharray:"100 100",strokeDashoffset:100-arc*100}),
      h("circle",{cx:100,cy:100,r:78,stroke:"#a88bdc66",strokeWidth:3,strokeDasharray:"1.2 6.968",fill:"none"})),
    h("img",{className:"wolfimg",src:LOGO,alt:""}),
    h("div",{className:"big"},fmt(fps)),
    h("div",{className:"unit"},paused?"LAST FPS":"OUTPUT FPS"));
});
const gameName = (app) => { try { const o=window.appStore?.GetAppOverviewByAppID(app);return o?.display_name || (app?"App "+app:""); } catch {return "";} };
function assistStatus(enabled, eng) {
  if(!enabled)return "Off";
  if(typeof eng.input_assist!=="boolean")return "Waiting";
  if(eng.input_assist!==enabled)return "Pending";
  const hints=(num(eng.input_braked)||0)+(num(eng.input_retimed)||0);
  const label=({off:"Idle",ambiguous:"Multiple pads",denied:"No access",unavailable:"No pad"})[eng.input_source]
    || (eng.input_confidence>=15?"Tracking":"Learning");
  return hints ? label+" · "+hints : label;
}
function Dash({s,act,busy}) {
  const on=s.mode!=="off", data=s.live||{}, eng=data.engine||{}, live=data.live||{};
  const hz=data.refresh, pace=num(live.pace), state=data.policy?.state;
  const fault=data.controller||(["error","conflict","outdated"].includes(state)?data.policy.message:null);
  const active=on && data.game && eng.state==="active" && !fault && state==="confirmed";
  const label=on?"Disable generation":"Enable generation";
  const status=!on?"Disabled":fault?"Unavailable":!data.game?"Waiting for a game":!active?"Starting":eng.predict_cooldown?"Recovering":live.paused?"Last sample":"Active";
  function stat(k,v,cls) {
    return h("div",{className:cls},h("b",null,v),h("small",null,k));
  }
  return h("div",null,
    h("div",{className:"stage"},
      h("div",{className:"status"+(active?" lit":"")},h("i"),status),
      h(Ring,{fps:live.fps,refresh:hz,paused:live.paused}),
      data.game && s.title ? h("div",{className:"game"},s.title):null,
      h("div",{className:"stats"},stat("Real FPS",fmt(live.real),"native"),stat("Pace",pace===null?"—":fmt(pace*100,1,"%")),stat("Display",fmt(hz,0," Hz")))),
    fault?h("div",{className:"err",role:"alert"},fault):null,
    h(Focusable,{className:"btn power"+(on?" on":""),label,active:on,disabled:busy,onClick:()=>act("set_mode",on?"off":"autopilot")},
      h("svg",{viewBox:"0 0 24 24",width:17,height:17,fill:"none",stroke:"currentColor",strokeWidth:2,strokeLinecap:"round"},h("path",{d:"M12 2v10 M6.4 5.6a9 9 0 1 0 11.2 0"})),label),
    h("div",{className:"controls"},
      h("div",{className:"row"},h("div",null,"Input Assist",h("small",{className:"assist-status"},assistStatus(s.input_assist,eng))),
        h(Tog,{label:"Input Assist",on:s.input_assist,disabled:busy,onChange:v=>act("set_input_assist",v)})),
      h("div",{className:"row"},"HUD",h(Tog,{on:s.hud,disabled:busy,onChange:v=>act("set_hud",v)}))),
    h("div",{className:"foot"},"SteamOS power · Eclipse test 1"));
}

function Gate({g,act,busy,version}) {
  const reboot=g.state==="reboot";
  const tiles=(a,b)=>h("div",{className:"steps"},h("div",{className:"st "+a},h("b",null,"1"),"Install"),h("div",{className:"st "+b},h("b",null,"2"),"Reboot"),h("div",{className:"st"},h("b",null,"3"),"Play"));
  const label=reboot?"Reboot now":g.replace?"Replace engine":g.state==="failed"?"Try again":g.update?"Update engine":"Install engine";
  return h("div",{className:"card hero col gate"},h("img",{className:"wolf",src:LOGO}),h("div",{className:"gh"},reboot?"Reboot to start the engine":g.replace?"Replace the KEDAVRA engine":"Install the KEDAVRA engine"),h("div",{className:"gp"},reboot?"Installed. Gamescope KEDAVRA starts with the next boot.":g.replace?"Replace the previous engine and reboot once.":"Install the generation-only engine, then reboot."),tiles(reboot?"done":"on",reboot?"on":""),h(Focusable,{className:"btn red",label,disabled:busy,onClick:()=>act(reboot?"reboot":"engine_install")},busy?"Applying…":label),g.error?h("div",{className:"note bad"},g.error):null,h("div",{className:"small"},"GFG Eclipse " + version));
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
  h("div",{className:"top"},h("div",{className:"brand"},h("img",{src:LOGO}),"GFG",h("b",null,"ECLIPSE")),h("div",{className:"chip"},h("i"),s?.live?.dock?"Dock":s?.device||"Steam Deck")),
  error?h("div",{className:"err",role:"alert"},error):null,
  !s?(error?h(Focusable,{className:"btn",label:"Retry",onClick:read},"Retry"):h("div",{className:"sub"},"Loading…")):s.gate?.state!=="ready"?h(Gate,{g:s.gate||{},act,busy,version:s.version}):h(Dash,{s,act,busy}));
}
const Icon=()=>h("img",{src:LOGO,width:20,height:20});
export default definePlugin(()=>({name:"GFG Eclipse",titleView:h("div",{className:window.DFL?.staticClasses?.Title},"GFG · ECLIPSE"),alwaysRender:false,content:h(Content),icon:h(Icon)}));
