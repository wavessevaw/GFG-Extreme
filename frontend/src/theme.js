export const css = `
.gfg{--bg:#0a0a0c;--s1:#141417;--s2:#1c1c21;--s3:#26262d;--line:#2e2e36;--tx:#f5f5f7;--tx2:#a1a1ab;--tx3:#6b6b76;--accent-rgb:185,144,255;--red:rgb(var(--accent-rgb));--redbg:rgba(var(--accent-rgb),0.13);--ok:#3ecf6e;--warn:#e3c04a;
 font-family:"Motiva Sans","Inter","Segoe UI",system-ui,sans-serif;color:var(--tx);box-sizing:border-box;-webkit-font-smoothing:antialiased;
 padding:10px 10px 18px;min-height:100%;background:linear-gradient(180deg,rgb(16,13,23) 0%,var(--bg) 22%,var(--bg) 100%)}
.gfg{--arc-glow:rgba(var(--accent-rgb),0.75)}
.gfg *{box-sizing:border-box}
.gfg .card{background:linear-gradient(160deg,rgb(24,22,26) 0%,var(--s1) 55%,#121214 100%);border:1px solid var(--line);border-radius:16px;padding:12px;margin-bottom:10px;box-shadow:inset 0 1px 0 rgba(255,255,255,.035)}
.gfg .hero{display:flex;gap:12px;align-items:center;background:radial-gradient(120% 110% at 22% 20%,rgba(var(--accent-rgb),0.16) 0%,rgb(25,21,35) 38%,var(--s1) 72%)}
.gfg .hero.col{flex-direction:column;text-align:center}
.gfg .ring{position:relative;flex:none}.gfg .ring svg{position:absolute;inset:0;transform:rotate(-90deg);overflow:visible}
.gfg .ring .arcg{filter:drop-shadow(0 0 6px rgba(var(--accent-rgb),0.75));transition:stroke-dashoffset .6s}
.gfg .ring .n{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center}
.gfg .wolfimg{display:block;filter:drop-shadow(0 0 6px rgba(var(--accent-rgb),0.6))}
.gfg .big{font-weight:800;line-height:1;font-variant-numeric:tabular-nums}
.gfg .sm{font-weight:700;letter-spacing:.14em;color:var(--tx2);margin-top:2px}
.gfg .note{font-size:10.5px;color:var(--tx2);background:var(--s2);border-radius:10px;padding:8px 9px;line-height:1.4;margin-top:8px}
.gfg .note.bad{color:#ffb4a8;background:#2a1010}
.gfg .btns{display:flex;gap:6px;margin-top:9px}.gfg .btns>div{flex:1}
.gfg .btn{text-align:center;font-size:11.5px;font-weight:800;padding:9px 0;border-radius:10px;background:var(--s3)}
.gfg .btn.red{background:linear-gradient(180deg,rgb(145,91,224),rgb(105,60,187));box-shadow:0 0 14px rgba(var(--accent-rgb),0.45)}
.gfg .sub{font-size:10.5px;color:var(--tx3);line-height:1.4}
.gfg .err{font-size:11px;color:#ffb4a8;background:#2a1010;border:1px solid #5a1a10;border-radius:10px;padding:7px 9px;margin-bottom:8px}
.gfg .row{display:block}
.gfg .gate{text-align:center;padding:18px 12px 16px}
.gfg .gate .wolf{display:block;width:60px;height:60px;margin:2px auto 10px;filter:drop-shadow(0 0 16px rgba(var(--accent-rgb),0.7))}
.gfg .gate .gh{font-size:14px;font-weight:800;margin:0 0 6px;line-height:1.25}
.gfg .gate .gp{font-size:10.5px;color:var(--tx2);line-height:1.45;margin:0 0 12px}
.gfg .steps{display:flex;gap:5px;margin:0 0 12px}
.gfg .steps .st{flex:1;min-width:0;border-radius:10px;padding:7px 2px;background:var(--s2);border:1px solid var(--line);font-size:9.5px;font-weight:700;color:var(--tx3);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gfg .steps .st b{display:block;font-size:12.5px;margin-bottom:1px}
.gfg .steps .st.on{color:var(--tx);border-color:rgba(var(--accent-rgb),0.6);background:linear-gradient(180deg,rgba(var(--accent-rgb),0.22),rgba(var(--accent-rgb),0.06));box-shadow:0 0 14px rgba(var(--accent-rgb),0.25)}
.gfg .steps .st.done{color:var(--ok)}
.gfg .gate>.steps,.gfg .gate>.btn,.gfg .gate>.btns,.gfg .gate>.note{align-self:stretch;width:100%}
.gfg .gate .btn{white-space:nowrap}
.gfg .gate .small{font-size:9.5px;color:var(--tx3);margin-top:9px;line-height:1.4}
.gfg .gate .note{text-align:left}
.gfg .gpfocus,.gfg :focus-visible{outline:none}
.gfg .btn.gpfocus,.gfg .btn:focus-visible,.gfg .gpfocus>.tile,.gfg :focus-visible>.tile{background:linear-gradient(180deg,#fff 0%,#dcdce2 100%)!important;color:#0a0a0c!important;border-color:#fff!important;box-shadow:0 0 16px rgba(255,255,255,.35)!important}
.gfg .btn.red.gpfocus,.gfg .btn.red:focus-visible,.gfg .gpfocus>.tile.on,.gfg :focus-visible>.tile.on{background:linear-gradient(180deg,#9461e9,#6236bb)!important;color:#fff!important;box-shadow:0 0 0 2px #fff,0 0 18px rgba(var(--accent-rgb),0.6)!important}
.gfg [aria-disabled=true]{opacity:.6;pointer-events:none}
.gfg .dashboard{padding:21px 16px 16px;gap:21px}.gfg .dashboard .btn{width:100%;padding:12px 8px;font-size:13px;border-radius:12px}
`;
