// Construye la carpeta del sitio: index.html (con QR adentro), miniaturas del catálogo y builtin.json
const { chromium } = require('/opt/npm-tools/node_modules/playwright');
const fs = require('fs'), path = require('path');
const OUT = process.argv[2] || '/home/claude/u-as-ia-1';
(async () => {
  const src = fs.readFileSync(__dirname + '/probador-unas-v0.html', 'utf8');
  const q = fs.readFileSync(__dirname + '/qrcode.js', 'utf8').replace(/<\/script/g, '<\\/script');
  const i = src.indexOf('<!--QRLIB-->'); const html = src.slice(0, i) + '<script>\n' + q + '\n</script>' + src.slice(i + 12);
  fs.writeFileSync(OUT + '/index.html', html);
  for (const f of ['portal.html', 'admin.html', 'panel.css', 'common.js', 'qrcode.js', 'terms.html']) if (fs.existsSync(__dirname + '/' + f)) fs.copyFileSync(__dirname + '/' + f, OUT + '/' + f);
  if (!fs.existsSync(OUT + '/config.js')) fs.copyFileSync(__dirname + '/config.js', OUT + '/config.js');   // nunca pisa la configuración real
  const b = await chromium.launch(); const p = await b.newPage(); const errs = []; p.on('pageerror', e => errs.push(e.message));
  await p.route('**/*', r => r.request().url().startsWith('file://') ? r.continue() : r.fulfill({ status: 404, body: '' }));
  await p.goto('file://' + OUT + '/index.html'); await p.waitForTimeout(400);
  if (errs.length) console.log('page errors', errs);
  const sw = await p.evaluate(() => window.__swatches());
  fs.mkdirSync(OUT + '/swatches', { recursive: true });
  for (const d of sw) fs.writeFileSync(`${OUT}/swatches/${d.id}.png`, Buffer.from(d.png.split(',')[1], 'base64'));
  fs.writeFileSync(OUT + '/builtin.json', JSON.stringify(sw.map(({ id, name, group }) => ({ id, name, group })), null, 1));
  console.log('swatches', sw.length, 'errores', errs); await b.close();
})();
