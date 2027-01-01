"""Static typography of the public status page. No external assets."""
STYLE="""
:root{color-scheme:light;--paper:#fff;--ink:#142f43;--soft:#415c6d;--line:#d7e1e3;--green:#08614f;--tint:#e3f3ef;--warm:#794000;--sand:#fff1d5;--alert:#952d2e;--rose:#fcebe8}
*{box-sizing:border-box}body{margin:0;background:#f4f7f7;color:var(--ink);font:16px/1.54 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.wrap{max-width:1052px;margin:0 auto;padding-inline:26px}
header{background:#123346;color:#fff}
header .wrap,.line{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header .wrap{padding-block:14px}header .wrap a{color:white;font-size:15px;text-decoration:none;padding:8px 2px;border:0}
a{color:#025c68;text-decoration-thickness:1px;text-underline-offset:.21em}
a:hover{text-decoration:underline;text-decoration-thickness:2px}
.brand{display:flex;align-items:center;gap:9px;font-size:19px;font-weight:680}
.brand svg{display:block;width:30px;height:30px}
main.wrap{padding-top:30px;padding-bottom:34px}
h1,h2,h3,p,ul{margin:0}h1{font-weight:700;font-size:clamp(26px,4vw,39px);letter-spacing:-.035em;line-height:1.12}
h2{font-size:23px;line-height:1.27;letter-spacing:-.018em}h3{font-size:17px}
p{color:var(--soft)}.muted,small{font-size:14px;color:var(--soft)}.lead{margin:8px 0 19px;max-width:780px}
a,button,summary{touch-action:manipulation;cursor:pointer}
button,a.action,.bar a,header a{font:inherit;display:inline-flex;align-items:center;justify-content:center;gap:5px;min-height:46px;line-height:1.28;padding:10px 14px;border-radius:10px;max-width:100%;white-space:normal;font-weight:600}
button,a.action{background:white;color:#095a55;border:1px solid #b9cecf}
button:hover,a.action:hover{background:#e9f4f1;border-color:#0b675b}
button.primary,button[aria-pressed=true]{color:white;background:#095f55;border-color:#095f55}
button:disabled{color:#314c5c;background:#e8edef;cursor:wait}button.primary:hover,button[aria-pressed=true]:hover{background:#064d46;color:white}
:focus-visible{outline:3px solid #14669a;outline-offset:3px}header a:focus-visible{outline-color:white}
.block,.metrics,.controls{background:var(--paper);border-radius:17px;border:1px solid var(--line)}
.block,.controls{padding:22px 24px}
.metrics{display:grid;grid-template-columns:1fr 1.2fr 1fr;overflow:hidden}
.metric{padding:18px 24px;min-width:0}
.metric+.metric{border-left:1px solid var(--line)}.metric strong{display:block;font-size:clamp(21px,2.6vw,27px);line-height:1.3;margin:5px 0;letter-spacing:-.02em}
.meta{font-size:14px;font-weight:660;color:var(--soft)}
.meter{display:flex;gap:3px;padding-block:9px 8px}
.meter i{height:8px;border-radius:2px;flex:1;min-width:2px;background:#cee0e2}
.meter .ok{background:#16836e}.meter .error{background:#c04a3e}.meter .review{background:#c08223}
.tag,.flag{background:var(--tint);color:var(--green);border-radius:8px;padding:5px 9px;line-height:1.38;font-size:14px;font-weight:650;display:inline-flex;align-items:center;gap:6px}
.review .flag,.hold,.soft{color:var(--warm);background:var(--sand)}
.error .flag,.alarm{color:var(--alert);background:var(--rose)}
.info{background:#e5eef4;color:#234b66}
#validation{display:flex;gap:7px;align-items:center;flex-wrap:wrap;margin:12px 0 0}
#verified{flex:1;font-size:15px;border-radius:11px;line-height:1.45;padding:12px 16px;min-width:min(100%,230px);font-weight:580}
#snapshot p{margin-top:6px}
.run{display:grid;gap:8px;margin:18px 0 27px}
.run .bar,.bar{display:flex;gap:6px 10px;flex-wrap:wrap;align-items:center}
.bar a{font-size:15px;padding-inline:6px}.run button,.bar a{max-width:100%}
.notice{border-radius:12px;background:#f2f6f7;padding:14px 16px;display:grid;gap:4px}
.notice .tag{justify-self:start}#schedule{line-height:1.45}
#schedule-note{font-size:15px;display:block}
#sources{scroll-margin-top:10px}.filters{display:flex;flex-wrap:wrap;gap:7px;margin:15px 0 10px}
.filters button{font-size:15px;padding:9px 13px}
.filters span{font-variant-numeric:tabular-nums}
#display{min-height:24px;font-size:14px;margin-bottom:6px}
ul{list-style:none;padding:0;border:1px solid var(--line);border-radius:15px;background:white}
li{border-bottom:1px solid var(--line)}
.foot details a{display:inline-flex;align-items:center;min-height:46px;max-width:100%;line-height:1.3;overflow-wrap:anywhere}
.foot details li{padding:4px 14px 12px;overflow-wrap:anywhere}
.foot details li:last-child{border-bottom:0}
li:last-child{border:0}summary{list-style:none;display:flex;gap:8px 14px;align-items:center;min-height:48px;padding:16px 20px;border-radius:12px}summary::-webkit-details-marker{display:none}
summary:hover{background:#f1f7f7}summary:after{content:"";width:8px;height:8px;flex:0 0 8px;border-right:2px solid #466876;border-bottom:2px solid #466876;transform:rotate(45deg);margin:0 3px 4px 4px}
[open]>summary:after{transform:rotate(225deg);margin-block:5px 0}
.title{flex:1;min-width:0}.title b,.title small{display:block}.title b{font-size:16px;font-weight:650}.title small{margin-top:3px}
.detail{padding:7px 20px 17px;display:grid;gap:6px;color:var(--soft);font-size:15px}
.detail .receipt{min-width:0;border-top:1px solid #dce6eb;margin-top:4px}
.detail .receipt summary{display:flex;justify-content:space-between;gap:8px;padding:8px 2px;min-height:46px;font-weight:600}
.detail .receipt p{margin-bottom:6px}
.detail strong{color:var(--ink)}.foot{margin-top:22px;display:grid;gap:11px}
code{display:block;margin-top:5px;background:#f3f6f7;padding:10px 12px;user-select:all;color:#234459;font:14px/1.55 ui-monospace,"SFMono-Regular",monospace;border-radius:8px;word-break:break-all}
[hidden]{display:none!important}.skip{position:absolute;top:-500px;left:8px;background:white;color:#102f42;padding:14px}.skip:focus{top:8px;z-index:8}
@media(max-width:720px){
 .wrap{padding-inline:16px}main.wrap{padding-block:22px}.lead{font-size:15px;margin-bottom:14px}
 .metrics{grid-template-columns:1fr 1fr}.metric{padding:13px 15px}.metric strong{font-size:20px}
 .metric:nth-child(2){grid-row:2;grid-column:1/3;border:0;border-top:1px solid var(--line)}
 .metric:nth-child(2) strong{font-size:18px}.meter{max-width:220px;padding-block:6px}
 .block,.controls{padding:17px}.bar{gap:6px}h2{font-size:21px}
 button{font-size:15px}#validation button{flex:1;white-space:nowrap}
 summary{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;padding:14px 16px}
 .flag{justify-self:start;grid-column:1}.title{grid-column:1}.title b{font-size:16px}
 summary:after{grid-column:2;grid-row:1/3}.detail{padding:7px 16px 16px}
 .filters button{font-size:14px;padding-inline:11px}.run .bar{gap:4px 9px}.run .bar a{padding-inline:1px}
 .run button{width:100%}.run .bar a{font-size:15px}.notice{padding:12px}.tag,.flag{font-size:13px}
}
@media(max-width:387px){
 .wrap{padding-inline:11px}header .wrap{padding-block:7px}.brand{font-size:17px;gap:6px}.brand svg{width:25px;height:25px}
 .block,.controls{padding:14px}.metric{padding:11px}.metric strong{font-size:18px}.meta,.muted,small{font-size:13px}
 .metric:nth-child(2) strong{font-size:17px}.filters{gap:6px}.filters button{padding:8px;font-size:14px}
 .title b{font-size:15px}.run .bar a{font-size:14px}#validation button{flex-basis:100%}h2{font-size:20px}
 .run{margin-block:15px 23px}.wrap header{gap:6px}
}
#run-days{border:1px solid var(--line);background:var(--paper);border-radius:13px;overflow-wrap:anywhere}
#run-days summary{cursor:pointer;justify-content:space-between;padding:11px 14px;font-weight:650;min-height:48px}
#day-info{padding:2px 14px 12px;margin:0}
#day-list{padding:0;margin:0;list-style:none}
#day-list>li{border-top:1px solid var(--line);border-bottom:0;display:grid;grid-template-columns:104px minmax(0,1fr) auto;align-items:center;gap:6px 12px;padding:9px 14px}
#day-list>li>div{display:grid;gap:2px}
#day-list time{display:grid;gap:1px;font-weight:620;font-size:15px}
#day-list li>div strong{font-size:15px;font-weight:630}
#day-list small{color:var(--soft);font-size:14px;font-weight:400}
#day-list li[data-state="success"] strong{color:var(--green)}
#day-list :is([data-state="absent"],[data-state="failure"]) strong{color:var(--alert)}
#day-list li[data-state="rerun"] strong{color:var(--warm)}
#day-list a{min-height:44px;padding:7px 2px;display:flex;align-items:center;font-size:15px;max-width:100%}
@media(max-width:650px){
 #day-list>li{grid-template-columns:91px minmax(0,1fr);gap:2px 8px;padding:10px 11px}
 #day-list a{grid-column:2;justify-self:start;width:fit-content;font-size:14px}
 #day-list li>div strong,#day-list time{font-size:14px}
 #day-list small{font-size:13px}
}
@media(max-width:355px){
 #day-list>li{display:flex;flex-direction:column;align-items:flex-start}
 #day-list time{display:flex;align-items:baseline;gap:6px;flex-wrap:wrap}
}
@media print{body{background:white;color:black}.skip,button,.bar,.filters,header a{display:none!important}summary{break-inside:avoid}li{break-inside:avoid}header{background:white;color:black}a{color:black}.block{break-inside:avoid}.wrap{padding-inline:4px}}
"""
LOGO='<svg aria-hidden="true" viewBox="0 0 32 32" fill="none" stroke="#8ae1d0" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round"><path d="m16 3 13 7-13 7-13-7zM3 16l13 7 13-7M3 22l13 7 13-7"/></svg>'
