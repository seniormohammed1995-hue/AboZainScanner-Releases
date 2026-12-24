// CI only: a browser with a phone's screen and touch. usage: phone.js <work dir> <chromium|webkit> photo...
const pw = require('playwright'), fs = require('fs'), path = require('path');
const [work, engine, ...photos] = process.argv.slice(2);
const wait = async f => { for (let i = 0; i < 900 && !fs.existsSync(path.join(work, f)); i++) await new Promise(r => setTimeout(r, 100)) };
(async () => {
  await wait('url');
  const url = fs.readFileSync(path.join(work, 'url'), 'utf8');
  const b = await pw[engine].launch();
  const phone = pw.devices[engine === 'webkit' ? 'iPhone 15' : 'Pixel 7'];
  const p = await (await b.newContext(phone)).newPage();
  p.on('pageerror', e => { console.log('page error', e.message); process.exitCode = 1 });
  const hosts = new Set(); p.on('request', r => hosts.add(new URL(r.url()).host));
  await p.goto(url);
  await p.waitForSelector('#pick:not([hidden])');
  await p.screenshot({ path: path.join(work, engine + '-1.png') });
  const t = Date.now();
  await p.setInputFiles('#files', photos);
  await p.waitForFunction(n => document.querySelectorAll('li span.ok, li span.bad').length === n, photos.length, { timeout: 60000 });
  await p.screenshot({ path: path.join(work, engine + '-2.png') });
  console.log(engine, b.version(), 'received', await p.locator('li span.ok').count(), 'of', photos.length, 'in', Date.now() - t, 'ms; hosts contacted:', hosts.size);
  const q = await (await b.newContext(phone)).newPage();
  await q.goto(url); await q.waitForTimeout(800);
  console.log('second phone refused:', !(await q.isVisible('#pick')));
  if (hosts.size !== 1 || await q.isVisible('#pick')) process.exitCode = 1;
  fs.writeFileSync(path.join(work, 'sent'), 'x');
  await wait('closed'); await b.close();
})().catch(e => { console.log(e.message); fs.writeFileSync(path.join(work, 'sent'), 'x'); process.exit(1) });
