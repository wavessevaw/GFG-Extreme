// SPDX-License-Identifier: GPL-3.0-or-later
// Steam owns the launch string. It stays in the client, never in settings,
// logs or RPCs. The only persisted state here is a list of Steam AppIDs.
export function appId(v) {
  const id = Number(v);
  return Number.isInteger(id) && id > 0 && id < 0x80000000 && id !== 769 ? id : 0;
}
export function target(win) {
  const store = win.SteamUIStore;
  const running = store?.MainRunningApp?.appid || store?.MainRunningAppID || win.DFL?.Router?.MainRunningApp?.appid;
  const page = win.location?.pathname?.match(/\/library\/app\/(\d+)(?:\/|$)/)?.[1];
  // Never pick the last played game, or a stale Gamescope focus during QAM.
  return {id:appId(running || page), running:!!running};
}
const marker = id => "GFG_ECLIPSE_APP=" + id + " GFG_DIRECT=1 ";
const args = "GFG_ECLIPSE_ARGS=1 %command%";
const token = "%command%";

// Accept one unquoted standalone placeholder with arbitrary simple wrappers,
// environment assignments and quoted arguments. Never evaluate shell text.
function simple(text) {
  let quote = "", escape = false, n = 0;
  if (/[\x00-\x1f\x7f]/.test(text)) return false;
  for (let i=0;i<text.length;i++) {
    const ch = text[i];
    if (text.startsWith(token,i)) {
      if (quote || escape || ++n>1 || (i && text[i-1]!==" ") ||
          (i+token.length<text.length && text[i+token.length]!==" ")) return false;
      i+=token.length-1;
    } else if (escape) escape=false;
    else if (ch==="\\" && quote!=="'") escape=true;
    else if (quote) { if (ch===quote) quote=""; }
    else if (ch==='"'||ch==="'") quote=ch;
    else if (";|&<>$()#\x60".includes(ch)) return false;
  }
  return !quote && !escape;
}

export function edit(id, text, on) {
  if (!appId(id) || typeof text !== "string") return null;
  const mine = marker(id);
  if (text.startsWith(mine)) {
    if (on) return text;
    const tail=text.slice(mine.length);
    if (tail===args) return "";
    if (tail.startsWith(args+" ")) return tail.slice(args.length+1);
    if (tail.startsWith("GFG_ECLIPSE_ARGS=")) return null;
    return tail;
  }
  if (!on) return text.includes("GFG_ECLIPSE_APP=") ? null : text;
  if (/\bGFG_(?:DIRECT(?:_DISABLE)?|ECLIPSE_[A-Z_]+)\s*=/.test(text)) return null;
  if (!simple(text) || /%command%/i.test(text.replace(token,""))) return null;
  // Prefix the entire command, never hand an assignment to an executable
  // as argv[1]. Plain Steam arguments belong AFTER the placeholder.
  const next=mine+(text.includes(token)?text:args+(text?" "+text:""));
  return new TextEncoder().encode(next).length<=1000 ? next : null;
}

function read(api,id,expected,timeout) {
  return new Promise((resolve,reject)=>{
    let sub,done=false;
    const finish=value=>{
      if(done)return;
      done=true;
      clearTimeout(timer);
      try{sub?.unregister();}catch{}
      if(typeof value==="string") resolve(value);
      else reject(Error("Steam launch options unavailable"));
    };
    const timer=setTimeout(()=>finish(),timeout);
    try {
      sub=api.RegisterForAppDetails(id,details=>{
        if(details?.unAppID!==undefined && details.unAppID!==id)return;
        const line=details?.strLaunchOptions;
        if(typeof line==="string" && (expected===undefined || line===expected))finish(line);
      });
      if(done)sub?.unregister();
    } catch {finish();}
  });
}

export async function syncOptions(api,id,on,valid=()=>true,timeout=1400) {
  if(!appId(id) || !api?.RegisterForAppDetails || !api?.SetAppLaunchOptions)return "skip";
  const before=await read(api,id,undefined,timeout);
  const next=edit(id,before,on);
  if(next===null)return "skip";
  if(next===before)return "same";
  if(await read(api,id,undefined,timeout)!==before || !valid())return "skip";
  // A concurrent Steam edit must never be overwritten by a blind rollback.
  api.SetAppLaunchOptions(id,next);
  await read(api,id,next,timeout);
  return "updated";
}

const key=win=>"gfg.eclipse.direct.owned.v1."+(Number(win.g_AccountID)||0);
const cache=new Map();
function owned(win) {
  try {
    const ids=JSON.parse(win.localStorage.getItem(key(win))||"[]");
    return new Set(ids.map(appId).filter(Boolean));
  } catch {return new Set(cache.get(key(win)));}
}
function remember(win,id,keep) {
  const ids=owned(win);
  if(keep)ids.add(id);else ids.delete(id);
  cache.set(key(win),[...ids]);
  try{
    if(ids.size)win.localStorage.setItem(key(win),JSON.stringify([...ids]));
    else win.localStorage.removeItem(key(win));
  }catch{}
}
export async function configure(win,chosen,on,ready,notify) {
  const api=win.SteamClient?.Apps, {id,running}=chosen;
  if(!on) {
    const ids=owned(win);
    if(id)ids.add(id);
    let incomplete=false;
    for(const n of ids) {
      try {
        const status=await syncOptions(api,n,false);
        if(status!=="skip")remember(win,n,false);
        else incomplete=true;
      } catch {incomplete=true;}
    }
    if(incomplete)notify("Generation is off. Check Steam launch options for a remaining Eclipse prefix.");
    return;
  }
  if(!ready || !id || !api) {
    notify("Optical mode active. Enable in a supported offline game's library page to connect Direct.");
    return;
  }
  try {
    const result=await syncOptions(api,id,true,()=>target(win).id===id);
    if(result!=="skip"){
      remember(win,id,true);
      if(result==="updated")notify(running?"Restart this offline game once for Direct. Optical mode is active now.":"Direct prepared for the next launch of this offline game.");
      return;
    }
  } catch {
    // The setter may have succeeded even if the Steam callback timed out.
    remember(win,id,true);
  }
  notify("Optical mode active. Steam launch options could not be safely updated or verified.");
}

// Extreme keeps title selection independent from the global power mode.
export async function directSetting(win,id) {
  const api=win.SteamClient?.Apps;
  if (!appId(id) || !api?.RegisterForAppDetails || !api?.SetAppLaunchOptions) return null;
  try {
    const line=await read(api,id,undefined,1400);
    if(line.startsWith(marker(id)))return edit(id,line,false)===null?null:true;
    return edit(id,line,true)===null?null:false;
  } catch {return null;}
}
export async function setDirect(win,id,on) {
  if(target(win).id!==id)return "skip";
  return syncOptions(win.SteamClient?.Apps,id,on,()=>target(win).id===id);
}
