// GFG Extreme Lite: one Dash, four generation modes.
import { css } from "./theme.js";
import { LOGO } from "./logo.js";
const R=window.SP_REACT,{useState,useEffect,useRef}=R;
const h=(t,p,...c)=>R.createElement(t,p,...c);
const rpc=Object.fromEntries(["get_state","set_mode","engine_install","reboot"].map(n=>[n,callable(n)]));
const n=(x,d=0)=>typeof x==="number"&&Number.isFinite(x)?x.toFixed(d):"—";
const color="#52d64a";
function Key({children,onClick,active=false,disabled=false}) {
 const F=window.DFL?.Focusable||"button";
 return h(F,{className:"lite-key"+(active?" active":""),onActivate:disabled?undefined:onClick,onClick:disabled?undefined:onClick,disabled,"aria-pressed":active},children);
}
function Ring({value,max,label,unit=""}) {
 const v=typeof value==="number"&&Number.isFinite(value)?Math.max(0,Math.min(1,value/max)):0;
 return h("div",{className:"lite-ring"},
 h("svg",{viewBox:"0 0 64 64"},h("circle",{cx:32,cy:32,r:27,fill:"none",stroke:"#303931",strokeWidth:5}),h("circle",{cx:32,cy:32,r:27,fill:"none",stroke:color,strokeWidth:5,strokeLinecap:"round",strokeDasharray:169.646,strokeDashoffset:169.646*(1-v),transform:"rotate(-90 32 32)"})),
 h("span",{className:"lite-ring-value"},n(value,unit==="W"?1:0),h("small",null,unit)),h("div",{className:"lite-ring-label"},label))
}
const MODES=[["quality","Quality"],["balanced","Balance"],["battery","Battery"],["autopilot","Autopilot"]];
function Content(){
 const [s,setS]=useState(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 const lock=useRef(false),seq=useRef(0);
 async function read(){const id=++seq.current;try{const next=await rpc.get_state();if(id===seq.current)setS(next)}catch(e){if(id===seq.current)setError(String(e?.message||e))}}
 useEffect(()=>{read();const t=setInterval(()=>{if(!lock.current)read()},1000);return()=>{clearInterval(t);seq.current++}},[]);
 async function act(name,...args){
  if(lock.current)return;lock.current=true;seq.current++;setBusy(true);setError("");
  try{const r=await rpc[name](...args);if(r?.ok===false)throw Error(r.error||"Operation failed");await read()}
  catch(e){setError(String(e?.message||e));await read()}
  finally{lock.current=false;setBusy(false)}
 }
 const live=s?.live||{},g=live.governor||{},e=live.engine||{},l=live.live||{},sensor=live.sensors||{},power=live.power||{};
 const gate=s?.gate||{},ready=gate.state==="ready",mode=s?.mode;
 const logo=h("span",{className:"lite-logo",style:{maskImage:"url("+LOGO+")",WebkitMaskImage:"url("+LOGO+")"}});
 const running=mode!=="off"&&live.game&&e.state==="active"&&live.policy?.state==="confirmed"&&live.mode===mode;
 const status=mode==="off"?(e.state==="active"||g.owned?"Stopping…":"Off"):running?"Generation active":live.controller||(!live.game?"Waiting for a game":"Measuring / applying");
 return h("div",{className:"gfg-lite"},h("style",null,css),
  h("header",null,logo,h("strong",null,"GFG EXTREME "),h("b",null,"LITE"),h("small",null,"4.1.0")),
  error?h("div",{className:"lite-error",role:"alert"},error):null,
  !s?h("p",null,"Loading…"):!ready?h("section",{className:"lite-card"},
     h("p",null,gate.state==="reboot"?"Reboot to start the Lite engine.":gate.error||"Install the generation-only engine. Remove the Pro engine first if switching editions."),
     h(Key,{disabled:busy,onClick:()=>act(gate.state==="reboot"?"reboot":"engine_install")},gate.state==="reboot"?"Reboot":"Install engine")):
   h("section",{className:"lite-card"},
     h("div",{className:"lite-status"},status),
     h("div",{className:"lite-rings"},h(Ring,{value:l.fps,max:live.refresh||90,label:"FPS"}),h(Ring,{value:l.real,max:live.refresh||90,label:"NATIVE"}),h(Ring,{value:typeof l.pace==="number"?100*l.pace:null,max:100,label:"PACE",unit:"%"}),h(Ring,{value:g.tdp_w??g.observed_tdp_w,max:g.ceiling_w||15,label:"TDP",unit:"W"}),h(Ring,{value:sensor.temp_c,max:100,label:"TEMP",unit:"°C"}),h(Ring,{value:power.percent,max:100,label:"BATTERY",unit:"%"})),
     h("div",{className:"lite-modes"},MODES.map(([k,label])=>h(Key,{key:k,active:mode===k,disabled:busy,onClick:()=>act("set_mode",mode===k?"off":k)},label))),
     h("p",{className:"lite-hint"},running&&e.cap_fps?("×"+n((live.refresh||90)/e.cap_fps,2)+" · "+e.cap_fps+" FPS source"):"Tap active mode to turn off")),
  busy?h("p",{className:"lite-wait"},"Applying…"):null);
}
export default definePlugin(()=>({name:"GFG Extreme Lite",titleView:h("div",{className:window.DFL?.staticClasses?.Title},"GFG · EXTREME LITE"),alwaysRender:false,content:h(Content),icon:h("div",{style:{width:24,height:24,backgroundColor:color,maskImage:"url("+LOGO+")",maskSize:"contain",maskRepeat:"no-repeat",WebkitMaskImage:"url("+LOGO+")",WebkitMaskSize:"contain",WebkitMaskRepeat:"no-repeat"}})}));
