// node aos/opendive/test_tools.cjs [renderer-dir]
// Local Chromium only. The fixture never launches a desktop utility or sends a task.
const assert = require('node:assert/strict');
const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const path = require('node:path');
const src = path.resolve(process.argv[2] || 'opendive-src/src/electron/renderer');

function fixture(tr) {
  window.launches = [];
  window.opendive = {
    info: async () => ({shortcuts: {}, actorConfigured: false, liveConfigured: false}),
    history: async () => [], onEvent: fn => window.emit = fn,
    resize() {}, barInteractive() {}, key() {},
    systemTools: async () => [
      {id: 'mate-keyboard', name: tr ? 'Klavye' : 'Keyboard', group: tr ? 'Ayarlar' : 'Settings'},
      {id: 'windows-wifi', name: 'Wi-Fi', group: 'Windows'},
    ],
    openTool: async id => {
      window.launches.push(id);
      if (id === 'mate-keyboard') return {ok:false, message:tr ? 'Klavye kullanılamıyor' : 'Keyboard unavailable'};
      return {ok: true, message: tr ? 'Araç açıldı' : 'Tool opened'};
    },
    start: async () => { throw new Error('Unexpected task submission'); },
  };
}

async function check(browser, locale, width, height) {
  const tr = locale === 'tr-TR';
  const page = await browser.newPage({locale, viewport:{width,height}, reducedMotion:'reduce', bypassCSP:true});
  const errors = [];
  page.setDefaultTimeout(3000);
  page.on('pageerror', e => errors.push(e.message));
  page.on('dialog', d => { errors.push('Unexpected confirmation'); void d.dismiss(); });
  await page.route(/^https?:/, r => r.abort());
  await page.addInitScript(fixture, tr);
  await page.goto(pathToFileURL(path.join(src,'bar.html')).href);
  await page.addScriptTag({path:require.resolve('axe-core/axe.min.js')});
  const press = key => page.keyboard.press(key);
  const focus = id => page.locator('#' + id + ':focus').waitFor();
  const dialog = page.getByRole('dialog',{name:tr ? /Sistem araçları/i : /System tools/i});
  const button = page.getByRole('button',{name:tr ? /Sistem araçları/i : /System tools/i});
  await page.evaluate(() => window.emit({type:'focus-task'}));
  await focus('prompt');
  await page.keyboard.insertText('draft');
  await press('Tab');
  await focus('settings');
  await press('Shift+Tab');
  await press('F7');
  await dialog.waitFor();
  await focus('toolFilter');
  await dialog.getByRole('option',{name:/Wi-Fi/}).waitFor({state:'attached'});
  const violations = await page.evaluate(async () => {
    const result = await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa','wcag22aa']}});
    return result.violations.map(v => [v.id, v.nodes.map(n => n.target)]);
  });
  await page.keyboard.insertText('no-such-result');
  await press('Enter');
  assert.deepEqual(await page.evaluate(() => window.launches), []);
  assert.ok(await dialog.isVisible());
  await press('Escape');
  await focus('prompt');
  assert.equal(await page.locator('#prompt').inputValue(),'draft');
  await button.focus();
  await press('Enter');
  await focus('toolFilter');
  await press('Escape');
  await focus('systemTools');
  await press('F7');
  await focus('toolFilter');
  await page.keyboard.insertText(tr ? 'klavye' : 'keyboard');
  await press('Enter');
  await focus('toolList');
  assert.match(await dialog.getByRole('status').innerText(),tr ? /Klavye kullanılamıyor/ : /Keyboard unavailable/);
  await press('Shift+Tab');
  await focus('toolFilter');
  await press('Control+a');
  await page.keyboard.insertText('wi-fi');
  await press('Tab');
  await focus('toolList');
  assert.equal(await dialog.getByRole('option').count(),1);
  await press('Enter');
  await dialog.waitFor({state:'hidden'});
  assert.deepEqual(await page.evaluate(() => window.launches),['mate-keyboard','windows-wifi']);
  assert.equal(await page.getByRole('alertdialog').count(),0);
  assert.match(await page.locator('#taskReport').innerText(),tr ? /Araç açıldı/ : /Tool opened/);
  assert.deepEqual(errors,[]);
  assert.deepEqual(violations,[]);
  console.log(locale,width,height,'F7, filter, Escape, focus, failed launch, retry, result, axe passed');
  await page.close();
}

(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    for (const locale of ['tr-TR','en-US'])
      for (const [width,height] of [[320,256],[1000,740]]) await check(browser,locale,width,height);
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
