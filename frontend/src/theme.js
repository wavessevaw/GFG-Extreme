export const css = `
.gfg{--accent:#bb96ff;--dim:#b3a9ca;position:relative;font-size:14px;color:#faf7ff;background:#13111e;border-radius:16px;box-sizing:border-box;padding:12px 12px 10px;font-family:"Motiva Sans",Arial,sans-serif;font-variant-numeric:tabular-nums;line-height:1.28}
.gfg *{box-sizing:border-box}
.gfg .top,.gfg .brand,.gfg .row,.gfg .status,.gfg .stats,.gfg .btn,.gfg .steps,.gfg .st{display:flex;align-items:center}
.gfg .top,.gfg .row,.gfg .stats{justify-content:space-between}
.gfg .brand{gap:5px;font-weight:800;letter-spacing:1.1px;font-size:13px}
.gfg .brand b{color:var(--accent)}
.gfg .brand img{height:24px;width:24px}
.gfg .chip,.gfg .foot,.gfg .small{color:var(--dim);font-size:11px;text-align:right}
.gfg .stage,.gfg .gate{text-align:center;border-radius:12px;margin:12px 0;background:radial-gradient(ellipse at 50% 40%,#4b3086 0%,#271e40 49%,#1e1a2e 80%);padding:12px}
.gfg .status{justify-content:center;gap:7px;color:var(--dim);font-size:12px;font-weight:600}
.gfg .status i{border-radius:100%;width:7px;height:7px;background:#88819b}
.gfg .status.lit{color:#e6d3ff}
.gfg .status.lit i{background:#d4beff;box-shadow:0 0 10px #ba73ff}
.gfg .ring{position:relative;display:flex;flex-direction:column;justify-content:center;align-items:center;width:190px;height:190px;margin:4px auto;max-width:100%}
.gfg .ring svg{position:absolute;inset:0;width:100%;height:100%;filter:drop-shadow(0 1px 5px #a367ff55)}
.gfg .ring .wolfimg{height:53px;width:53px;margin-bottom:1px}
.gfg .big{font-size:42px;font-weight:700;letter-spacing:-1.6px;line-height:1.05}
.gfg .unit{font-size:10px;font-weight:700;letter-spacing:1.6px;color:#d4c3f6;margin:4px 0 8px}
.gfg .game{font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin:1px 4px 11px;font-weight:600}
.gfg .stats{border-top:1px solid #ffffff19;padding-top:10px;justify-content:center}
.gfg .stats>div{flex:1}
.gfg .stats>div+div{border-left:1px solid #ffffff19}
.gfg .stats b{font-size:15px}
.gfg small{display:block;color:var(--dim);font-size:11px;margin-top:3px}
.gfg [role=button]{cursor:pointer}
.gfg [role=button]:is(:focus-visible,.gpfocus){outline:3px solid white;outline-offset:2px}
.gfg [aria-disabled=true]{opacity:.65}
.gfg .btn{min-height:44px;background:var(--accent);color:#1f122d;font-size:14px;font-weight:700;gap:8px;justify-content:center;border-radius:10px}
.gfg .btn.on{color:#ebdfff;background:#372655;border:1px solid #8363ba}
.gfg .controls{background:#211e31;border-radius:12px;padding:0 13px;margin-top:12px}
.gfg .row{min-height:49px;gap:9px;padding:10px 0;font-weight:500}
.gfg .row+.row{border-top:1px solid #ffffff19}
.gfg .tog{width:42px;height:24px;background:#4b475d;border-radius:20px;position:relative;flex-shrink:0}
.gfg .tog:after{content:"";position:absolute;inset:3px auto auto 3px;width:18px;height:18px;border-radius:100%;background:#faf9ff}
.gfg .tog.on{background:#9562f2}
.gfg .tog.on:after{left:21px}
.gfg .small,.gfg .foot{text-align:center;margin-top:12px}
.gfg .gate .wolf{width:90px;margin:10px auto}
.gfg .gh{font-size:18px;font-weight:700}
.gfg .gp,.gfg .sub{padding:10px 0;font-size:13px;color:#ccc1df}
.gfg .steps{justify-content:space-around;font-size:12px;margin:12px 0 18px}
.gfg .st{flex-direction:column;gap:6px;color:#b5aaca}
.gfg .st b{padding:5px;width:26px;border-radius:50%;background:#393350}
.gfg .st.on b,.gfg .st.done b{background:#8053d1;color:white}
.gfg .err,.gfg .bad{margin:8px 0;color:#ffbdbe;font-size:13px;overflow-wrap:anywhere}
`;
