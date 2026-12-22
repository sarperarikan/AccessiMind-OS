// node aos/opendive/test_a11y.cjs [renderer-dir] (playwright, axe-core, Chrome).
// Real renderer code on file:// with an isolated, offline preload fixture.
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const src = path.resolve(process.argv[2] || 'opendive-src/src/electron/renderer');

function preload(presets) {
  const settings = {
    presets,version:'0.4.0', actorConfigured:true, actorProvider:'ollama', model:'local',
    capture:{width:1280,height:720,fps:2}, shortcuts:{focus:'Ctrl+Shift+Space',stop:'Ctrl+Shift+F10'},
    discovery:{ollama:{models:['local'],available:true},envHints:[]}, keyStorage:{sessionOnly:true}
  };
  const checks = {checks:[], summary:{passed:0,total:0}};
  window.opendive = {
    saveSettings:async patch=>{
      window.savedOpenAI=patch.preset==='openai' && patch.apiKey==='fixture-only';
      return {ok:true,settings:{...settings,liveProvider:'openai',liveConfigured:true,actorProvider:'none'}};
    },
    settings:async()=>settings,info:async()=>settings,onEvent:f=>window.emit=f,
    onboarding:async()=>({...checks,settings,presets}), onboardingChecks:async()=>checks,
    updateState:async()=>({status:'idle'}),history:async()=>[],resize(){},barInteractive(){},key(){},
    confirmRespond:(id,yes)=>window.reply={id,yes}
  };
}

async function audit(browser,screen,width,height,locale){
  const p = await browser.newPage({viewport:{width,height},locale,bypassCSP:true,reducedMotion:'reduce'});
  const issues=[];
  p.on('pageerror',e=>issues.push(e.stack));
  await p.route(/^https?:/,r=>r.abort());
  await p.addInitScript(preload,require('../../opendive-src/dist/src/core/onboarding').PROVIDER_PRESETS);
  await p.goto(pathToFileURL(path.join(src,screen+'.html')).href);
  await p.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
  const focus=()=>p.evaluate(()=>document.activeElement.id || document.activeElement.tagName);
  if(screen==='bar') {
    await p.evaluate(()=>window.emit({type:'focus-task'}));
    await p.waitForTimeout(200);
    if(await focus()!=='prompt') issues.push('task focus');
    if(!await p.getByRole('textbox',{name:locale==='tr-TR'?'Görev':'Task',exact:true}).count())issues.push('task accessible name');
  }
  if(screen!=='bar'){
    const first=p.getByRole('radio',{name:/Gemini/i}).first();
    if(!await first.count())issues.push('missing Gemini radio');
    else {
      await first.focus();
      await p.keyboard.press('ArrowRight');
      const selected=p.getByRole('radio',{name:/OpenAI/i,checked:true});
      if(!await selected.count())issues.push('ArrowRight failed provider selection');
      await p.keyboard.press('ArrowLeft');
    }
  }
  const inspect=async()=>{
    const violations=await p.evaluate(async()=>{
      const {violations}=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});
      return violations.map(v=>v.id+' '+v.nodes.length+' '+v.nodes.slice(0,5).map(n=>n.target.join(' ')).join(','));
    });
    issues.push(...violations);
  };
  await inspect();
  const overflow=await p.evaluate(()=>[...document.querySelectorAll('html,body,main,.scroll,.island')].filter(el=>el.clientWidth&&el.scrollWidth>el.clientWidth+1).map(el=>el.tagName+'.'+el.className+' '+el.scrollWidth));
  if(overflow.length)issues.push('overflow '+overflow);
  const visited=new Set(),clipped=new Set();
  let wrap=0;
  for(let i=0;i<60;i++){
    await p.keyboard.press('Tab');
    const [name,out]=await p.evaluate(()=>{
      const a=document.activeElement;
      if(a===document.body)return ['body',false];
      const r=a.getBoundingClientRect();
      return [a.id || a.tagName+':'+a.textContent.trim().slice(0,20),r.left< -1||r.right>innerWidth+1||r.top>=innerHeight||r.bottom<=0||!r.width||!r.height];
    });
    if(name==='body'){if(++wrap===2)break;continue;}
    visited.add(name);
    if(out)clipped.add(name);
  }
  if(clipped.size)issues.push('clipped '+[...clipped].join(','));
  if(visited.size<3)issues.push('too few tabbable controls');
  if(screen==='bar'){
    await p.evaluate(()=>window.emit({type:'focus-task'}));
    await p.waitForTimeout(180);
    await p.evaluate(()=>window.emit({type:'confirm',id:1,question:'Allow text input?'}));
    await p.waitForTimeout(150);
    if(await focus()!=='deny')issues.push('confirmation focus');
    await inspect();
    if(!await p.getByRole('alertdialog',{name:'Allow text input?'}).count())issues.push('missing confirmation name');
    await p.keyboard.press('Tab');
    if(await focus()!=='approve')issues.push('Tab to approval');
    await p.keyboard.press('Shift+Tab');
    if(await focus()!=='deny')issues.push('Shift Tab to deny');
    await p.keyboard.press('Escape');
    await p.waitForTimeout(100);
    if(await focus()!=='prompt')issues.push('task focus not restored');
    if(!await p.evaluate(()=>window.reply?.yes===false && window.reply.id===1))issues.push('Escape did not deny');
  }
  if(screen==='settings'){
    await p.getByRole('radio',{name:/OpenAI Realtime/}).check();
    const field=p.locator('#provider-apiKey');
    await field.fill('fixture-only');
    await field.press('Control+s');
    await p.waitForTimeout(120);
    if(!await p.evaluate(()=>window.savedOpenAI))issues.push('Ctrl+S did not apply OpenAI key');
    if(await field.inputValue())issues.push('key left in input');
  }
  console.log(screen,width,height,locale,'tab stops',visited.size,JSON.stringify([...new Set(issues)]));
  if(issues.length)process.exitCode=1;
  await p.close();
}

(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try{
    for(const locale of ['tr-TR','en-US']){
      for(const [width,height] of [[320,256],[320,640],[1000,740]]){
        await Promise.all(['bar','settings','onboarding'].map(s=>audit(browser,s,width,height,locale)));
      }
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1});

