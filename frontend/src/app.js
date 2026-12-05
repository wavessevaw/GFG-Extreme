// GFG Extreme Lite: FG and TDP Governor only.
import { css } from "./theme.js";
import { LOGO } from "./logo.js";
const R=window.SP_REACT,{useState,useEffect,useRef}=R;
const h=(t,p,...c)=>R.createElement(t,p,...c);
const rpc=Object.fromEntries(["get_state","set_profile","drop_game_profile","set_section","engine_install","engine_uninstall","reboot","diagnose","take_over"].map(n=>[n,callable(n)]));
const n=(x,d=0)=>typeof x==="number"&&Number.isFinite(x)?x.toFixed(d):"—";
const color="#52d64a";
function Key({children,onClick,active=false,disabled=false}) {
 const F=window.DFL?.Focusable||"button";
 return h(F,{className:"lite-key"+(active?" active":""),onActivate:disabled?undefined:onClick,onClick:disabled?undefined:onClick,disabled,"aria-pressed":active},children);
}
function Card({title,children}) {return h("section",{className:"lite-card"},h("h3",null,title),children)}
function Ring({value,max,label,unit=""}) {
 const v=typeof value==="number"?Math.max(0,Math.min(1,value/max)):0;
 return h("div",{className:"lite-ring"},
 h("svg",{viewBox:"0 0 64 64"},h("circle",{cx:32,cy:32,r:27,fill:"none",stroke:"#303931",strokeWidth:5}),h("circle",{cx:32,cy:32,r:27,fill:"none",stroke:color,strokeWidth:5,strokeLinecap:"round",strokeDasharray:169.646,strokeDashoffset:169.646*(1-v),transform:"rotate(-90 32 32)"})),
 h("span",{className:"lite-ring-value"},n(value,unit==="W"?1:0),h("small",null,unit)),h("div",{className:"lite-ring-label"},label))
}
function Content(){
 const [s,setS]=useState(null),[tab,setTab]=useState("Dash"),[error,setError]=useState(""),[busy,setBusy]=useState(false),[diag,setDiag]=useState(null);
 const lock=useRef(false),seq=useRef(0);
 async function read(){const id=++seq.current;try{const next=await rpc.get_state();if(id===seq.current)setS(next)}catch(e){if(id===seq.current)setError(String(e?.message||e))}}
 useEffect(()=>{read();const t=setInterval(()=>{if(!lock.current)read()},1000);return()=>{clearInterval(t);seq.current++}},[]);
 async function act(name,...args){
  if(lock.current)return;lock.current=true;seq.current++;setBusy(true);setError("");
  try{const r=await rpc[name](...args);if(r?.ok===false)throw Error(r.error||r.message||"Operation failed");if(name==="diagnose")setDiag(r);await read()}
  catch(e){setError(String(e?.message||e));await read()}
  finally{lock.current=false;setBusy(false)}
 }
 const live=s?.live||{},settings=s?.settings||{},g=live.governor||{},e=live.engine||{},l=live.live||{},p=live.pilot||{},sensor=live.sensors||{},power=live.power||{};
 const key=s?.profiles?.active||"default",profile=settings.profiles?.[key]||settings.profiles?.default||{},scope=key==="default"?"default":"game";
 const gate=s?.gate||{},ready=gate.state==="ready",mode=profile.objective||"autopilot";
 const section=(k,v)=>act("set_section",k,v);
 const logo=h("span",{className:"lite-logo",style:{maskImage:"url("+LOGO+")",WebkitMaskImage:"url("+LOGO+")"}});
 const modeBtn=(k,v)=>h(Key,{key:k,active:mode===k,disabled:busy,onClick:()=>act("set_profile",scope,{objective:k})},v);
 return h("div",{className:"gfg-lite"},h("style",null,css),
  h("header",null,logo,h("strong",null,"GFG EXTREME "),h("b",null,"LITE"),h("small",null,"4.1.0")),
  error?h("div",{className:"lite-error",role:"alert"},error):null,
  !s?h("p",null,"Loading…"):!ready?h(Card,{title:"GSF KEDAVRA ENGINE"},
     h("p",null,gate.state==="reboot"?"Reboot to start the Lite engine.":gate.error||"Install the generation-only engine. Remove the Pro engine first if switching editions."),
     h(Key,{disabled:busy,onClick:()=>act(gate.state==="reboot"?"reboot":"engine_install")},gate.state==="reboot"?"Reboot":"Install / Reinstall")):
   h(R.Fragment,null,h("nav",null,["Dash","Setup"].map(t=>h(Key,{key:t,active:tab===t,onClick:()=>setTab(t)},t))),
    tab==="Dash"?h(R.Fragment,null,
     h(Card,{title:"LIVE"},h("div",{className:"lite-status"},live.game?(e.state==="active"?"Generation active":p.reason||"Measuring"): "Waiting for a game"),
      h("div",{className:"lite-rings"},h(Ring,{value:l.fps,max:live.refresh||90,label:"FPS"}),h(Ring,{value:l.real,max:live.refresh||90,label:"NATIVE"}),h(Ring,{value:typeof l.pace==="number"?100*l.pace:null,max:100,label:"PACE",unit:"%"}),h(Ring,{value:g.tdp_w??g.observed_tdp_w,max:g.ceiling_w||15,label:"TDP",unit:"W"}),h(Ring,{value:sensor.temp_c,max:100,label:"TEMP",unit:"°C"}),h(Ring,{value:power.percent,max:100,label:"BATTERY",unit:"%"}))),
     h(Card,{title:"FRAME GENERATION"},h("div",{className:"lite-row"},h(Key,{active:profile.fg!=="off",disabled:busy,onClick:()=>act("set_profile",scope,{fg:profile.fg==="off"?"auto":"off"})},profile.fg==="off"?"OFF":"AUTO"),h("span",null,e.state==="active"?"×"+(live.refresh&&e.cap_fps?n(live.refresh/e.cap_fps,2):e.multiplier):"—")),
      h("p",null,"Source cap: "+n(e.cap_fps)+" FPS · "+(live.policy?.state||"waiting"))),
     h(Card,{title:"TDP GOVERNOR"},h(Key,{active:!!settings.power?.enabled,disabled:busy,onClick:()=>section("power",{enabled:!settings.power?.enabled})},settings.power?.enabled?"Governor ON":"Governor OFF"),
      h("div",{className:"lite-modes"},modeBtn("autopilot","Autopilot"),modeBtn("battery","Battery"),modeBtn("balanced","Balance"),modeBtn("quality","Quality")),
      h("p",null,g.message||g.reason||g.phase||"Waiting for a verified operating point")),
     h(Card,{title:"PROFILE"},h("div",{className:"lite-row"},h(Key,{active:scope==="default",disabled:busy,onClick:()=>act("drop_game_profile")},"All games"),h(Key,{active:scope==="game",disabled:busy||!live.game,onClick:()=>act("set_profile","game",{})},"This game")))):
    h(R.Fragment,null,h(Card,{title:"ENGINE"},h("p",null,"GSF Kedavra · Generation-only"),h(Key,{disabled:busy,onClick:()=>act("engine_install")},"Reinstall"),h(Key,{disabled:busy,onClick:()=>act("engine_uninstall")},"Remove engine"),h(Key,{disabled:busy,onClick:()=>act("reboot")},"Reboot"),h(Key,{disabled:busy,onClick:()=>act("diagnose")},"Diagnostics"),
      diag?h("div",null,(diag.checks||[]).map(c=>h("p",{key:c.key},(c.ok?"OK · ":"FAIL · ")+c.text))):null),
     h(Card,{title:"HUD"},h(Key,{active:!!settings.hud?.enabled,disabled:busy,onClick:()=>section("hud",{enabled:!settings.hud?.enabled})},settings.hud?.enabled?"HUD ON":"HUD OFF"),h("div",{className:"lite-modes"},["top-left","top-right","bottom-left","bottom-right"].map(k=>h(Key,{key:k,active:settings.hud?.position===k,disabled:busy,onClick:()=>section("hud",{position:k})},k.replace("-"," "))))),
     h(Card,{title:"GENERATION SETTINGS"},h(Key,{active:!!settings.engine?.above_x3,disabled:busy,onClick:()=>section("engine",{above_x3:!settings.engine?.above_x3})},"Allow above ×3"),live.controller?h(Key,{disabled:busy,onClick:()=>act("take_over")},"Take over"):null))),
  busy?h("p",{className:"lite-wait"},"Applying…"):null);
}
export default definePlugin(()=>({name:"GFG Extreme Lite",titleView:h("div",{className:window.DFL?.staticClasses?.Title},"GFG · EXTREME LITE"),alwaysRender:false,content:h(Content),icon:h("div",{style:{width:24,height:24,backgroundColor:color,maskImage:"url("+LOGO+")",maskSize:"contain",maskRepeat:"no-repeat",WebkitMaskImage:"url("+LOGO+")",WebkitMaskSize:"contain",WebkitMaskRepeat:"no-repeat"}})}));
