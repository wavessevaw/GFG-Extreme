import assert from "node:assert/strict";
import { target, edit, syncOptions, configure, directSetting, setDirect } from "../src/direct.js";

const prefix="GFG_ECLIPSE_APP=12345 GFG_DIRECT=1 ";
for(const line of ["", "-skipintro   -dx12", "MANGOHUD=1 %command%", "env MOD=yes gamemoderun %command% -foo",
  'WINEDLLOVERRIDES="dinput8=n,b" "/path with spaces/mod" --run %command% -arg', "  bash ./run.sh  %command%  ", "%command%", 'LANG=ru_RU.UTF-8 %command%']) {
  const next=edit(12345,line,true);
  assert.equal(next.split("%command%").length,2);
  assert.equal(next.indexOf(prefix),0);
  if(line.includes("%command%"))assert.equal(next.slice(prefix.length),line);
  assert.equal(edit(12345,next,true),next);
  assert.equal(edit(12345,next,false),line);
  assert.equal(edit(12346,next,false),null);
  assert.equal(edit(12345,next+" -newmod",false),line?line+" -newmod":"-newmod");
}
for(const line of ["%command% %command%","sh -c '%command%'","%command% | tee file","a\nb","x".repeat(1033),
  "GFG_DIRECT=1 %command%","GFG_DIRECT_DISABLE=1 %command%","bad%command%", "bash $VAR %command%","'unfinished", "%COMMAND%"]) {
  assert.equal(edit(12345,line,true),null);
  assert.equal(edit(12345,line,false),line);
}
assert.equal(edit(769,"",true),null);
assert.equal(edit(0x80000001,"",true),null);
const original="foo %command% -x";
assert.equal(edit(12345,prefix+"other "+original,false),"other "+original);
let line=original, reads=0, cleanup=0, writes=0, changed=false;
const api={
  RegisterForAppDetails(id,fn){
    ++reads;
    if(changed && !(reads%2))line="edited %command%";
    fn({unAppID:999,strLaunchOptions:""}); // stale subscription
    fn({unAppID:id,strLaunchOptions:line});
    return {unregister(){++cleanup}};
  },
  SetAppLaunchOptions(id,text){writes++;line=text}
};
assert.equal(await syncOptions(api,12345,true,()=>false),"skip");
assert.equal(writes,0);
changed=true;
assert.equal(await syncOptions(api,12345,true),"skip");
assert.equal(writes,0);
changed=false;line=original;
const storage=new Map();
const win={SteamClient:{Apps:api}, SteamUIStore:{MainRunningAppID:12345},location:{pathname:"/library/app/16"},
  localStorage:{setItem:(k,v)=>storage.set(k,v),getItem:k=>storage.get(k),removeItem:k=>storage.delete(k)}};
assert.equal(target(win).id,12345);
const toast=[];
await configure(win,target(win),true,true,s=>toast.push(s));
assert.equal(line,prefix+original);
assert.equal(writes,1);
assert(toast[0].includes("Restart"));
assert.equal([...storage.values()][0],"[12345]");
await configure(win,target(win),true,true,()=>{});
assert.equal(writes,1);
win.SteamUIStore={};
assert.equal(target(win).id,16);
win.location.pathname="/home";
assert.equal(target(win).id,0);
line+=" -changed";
await configure(win,target(win),false,true,()=>{});
assert.equal(line,original+" -changed");
assert.equal(storage.size,0);
assert.equal(cleanup,reads);
const slow={...api,RegisterForAppDetails(id,fn){queueMicrotask(()=>fn({strLaunchOptions:line}));return {unregister(){}}}};
assert.equal(await syncOptions(slow,12345,true),"updated");
assert.equal(await syncOptions(slow,12345,false),"updated");
await assert.rejects(syncOptions({...slow,SetAppLaunchOptions(){}},12345,true,()=>true,25));
assert.equal(line,original+" -changed");
console.log("PASS Steam options preservation, targeting, idempotency, external edits, readback and cleanup");

// Extreme modifies only the specifically selected, supported offline game.
win.location.pathname="/library/app/12345";
const saved=line;
assert.equal(await directSetting(win,12345),false);
assert.equal(await setDirect(win,12345,true),"updated");
assert.equal(await directSetting(win,12345),true);
assert.equal(await setDirect(win,45,false),"skip");
assert.equal(await setDirect(win,12345,false),"updated");
assert.equal(line,saved);
line="env A=1 %command% | tee logfile";
assert.equal(await directSetting(win,12345),null);
assert.equal(await setDirect(win,12345,true),"skip");
console.log("PASS Direct offline opt-in and per-title restoration");
