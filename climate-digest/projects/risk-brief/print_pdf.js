// Print every HTML report in a folder to PDF with the preinstalled Chromium (Playwright).
// Usage: node print_pdf.js out/            -> out/pdf/<same name>.pdf
//        node print_pdf.js out/ --png      -> also a screenshot of each page (for checking the layout)
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const dir = path.resolve(process.argv[2] || 'out');
  const png = process.argv.includes('--png');
  const files = fs.readdirSync(dir).filter(f => f.endsWith('.html')).sort();
  if (!files.length) { console.error('No HTML files in ' + dir); process.exit(1); }
  const out = path.join(dir, 'pdf');
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 900, height: 1200 } });
  for (const f of files) {
    await page.goto('file://' + path.join(dir, f));
    await page.emulateMedia({ media: 'print', colorScheme: 'light' });
    await page.pdf({ path: path.join(out, f.replace(/\.html$/, '.pdf')), format: 'A4', printBackground: true,
                     margin: { top: '14mm', bottom: '14mm', left: '13mm', right: '13mm' } });
    if (png) {
      await page.emulateMedia({ media: 'screen', colorScheme: 'light' });
      await page.screenshot({ path: path.join(out, f.replace(/\.html$/, '.png')), fullPage: true });
    }
    console.log('printed', f);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
