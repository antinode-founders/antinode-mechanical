const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ deviceScaleFactor: 1, viewport: { width: 1000, height: 720 } });
  for (const f of process.argv.slice(2)) {
    await p.goto('file://' + f);
    await p.screenshot({ path: f.replace(/\.svg$/, '.png'), fullPage: true });
  }
  await b.close();
})();
