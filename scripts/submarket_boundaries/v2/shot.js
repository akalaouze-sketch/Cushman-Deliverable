const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const errs=[];
const p=await b.newPage({viewport:{width:760,height:900},deviceScaleFactor:2});p.on('pageerror',e=>errs.push(e.message));
await p.goto('file://'+process.cwd()+'/out/index.html');await p.waitForTimeout(300);await p.locator('#wrap').screenshot({path:'s_all.png'});
await p.selectOption('#pick',{label:'Las Colinas'});await p.locator('#wrap').screenshot({path:'s_lc.png'});
await p.selectOption('#pick',{label:'LBJ Freeway'});await p.locator('#wrap').screenshot({path:'s_lbj.png'});
const q=await b.newPage({viewport:{width:310,height:700},deviceScaleFactor:2});await q.goto('file://'+process.cwd()+'/out/index.html');await q.selectOption('#pick',{label:'Uptown/Turtle Creek'});await q.locator('#wrap').screenshot({path:'s_small.png'});
console.log('errors',errs);await b.close()})()
