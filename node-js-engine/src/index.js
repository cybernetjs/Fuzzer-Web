import { chromium } from 'playwright';

async function run() {
  const target = process.argv[2];
  if (!target) {
    console.error('Usage: npm run crawl -- <url>');
    process.exit(1);
  }

  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({
    userAgent: 'Mozilla/5.0 (compatible; AuditBot/1.0; +authorized-security-testing)'
  });
  const page = await context.newPage();

  const responses = [];
  page.on('response', (response) => {
    responses.push({
      url: response.url(),
      status: response.status(),
      headers: response.headers()
    });
  });

  await page.goto(target, { waitUntil: 'networkidle', timeout: 30000 });

  const forms = await page.$$eval('form', (nodes) =>
    nodes.map((n) => ({
      action: n.getAttribute('action') || '',
      method: (n.getAttribute('method') || 'get').toLowerCase(),
      inputs: Array.from(n.querySelectorAll('input,textarea,select')).map((i) => i.getAttribute('name') || '')
    }))
  );

  const links = await page.$$eval('a[href]', (nodes) =>
    nodes.map((n) => n.getAttribute('href')).filter(Boolean)
  );

  console.log(
    JSON.stringify(
      {
        target,
        discovered_forms: forms,
        discovered_links: links,
        observed_responses: responses.slice(0, 250)
      },
      null,
      2
    )
  );

  await browser.close();
}

run().catch((error) => {
  console.error(error);
  process.exit(1);
});
