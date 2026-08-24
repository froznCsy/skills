#!/usr/bin/env node
/**
 * LXCat cross-section downloader using Playwright.
 *
 * Walks the LXCat step-by-step wizard and downloads cross-section data
 * in native LXCat format for a given species.
 *
 * Usage:
 *   node lxcat_download.js --db MORGAN --species SiH4 [--out DIR]
 *   node lxcat_download.js --db IST-LISBON --species H2 [--out DIR]
 *   node lxcat_download.js --list-dbs
 *   node lxcat_download.js --list-species --db MORGAN
 *
 * Requirements (once):
 *   npm install playwright
 *   npx playwright install chromium
 */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const DB_IDS = {
  'BOLOS': '1',            // older alias
  'BSR': '2',
  'BIAGI': '6',
  'BIAGIV7.1': '3',
  'BORDAGE': '7',
  'CHRISTOPHOROU': '154',
  'FLINDERS': '10',
  'HAYASHI': '11',
  'IAEA-ALADDIN': '157',
  'IST-LISBON': '12',
  'ITM': '12',            // ITM is IST-Lisbon (LXCat team's own DB)
  'ITIKAWA': '13',
  'LAPORTA': '433',
  'MORGAN': '16',
  'NGFSRDW': '17',
  'PHELPS': '19',
  'PUECH': '20',
  'QUANTEMOL': '21',
  'SIGLO': '22',
  'TRINITI': '24',
  'VIEHLAND': '26',
};

const UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36';

function parseArgs() {
  const args = {};
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith('--')) {
      const key = argv[i].slice(2).toUpperCase();
      const val = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[i + 1] : true;
      args[key] = val;
      if (val !== true) i++;
    }
  }
  return args;
}

async function waitForNav(page, ms = 5000) {
  await page.waitForTimeout(ms);
}

async function agreeTermsIfNeeded(page) {
  // If current page is the terms-of-use page, click YES and return
  const yesHref = await page.evaluate(() => {
    const a = Array.from(document.querySelectorAll('a')).find(a => /YES/i.test(a.textContent));
    return a ? a.href : null;
  });
  if (yesHref) {
    await page.goto(yesHref, { waitUntil: 'domcontentloaded', timeout: 60000 });
    await waitForNav(page, 4000);
    console.log('[terms] accepted');
    return true;
  }
  return false;
}

async function submitFormAndHandleTerms(page, action) {
  await submitForm(page, action);
  await waitForNav(page, 6000);
  // after submit, if we land on terms page, accept and continue
  const accepted = await agreeTermsIfNeeded(page);
  if (accepted) {
    // terms page returns us to the previous step (set_processes or set_specB); 
    // if there is a form for the next step, the caller re-submits.
  }
}

async function submitForm(page, action, options = {}) {
  await page.evaluate(({ action }) => {
    const form = Array.from(document.querySelectorAll('form'))
      .find(f => f.getAttribute('action') === action);
    if (!form) throw new Error(`Form not found: ${action}`);
    form.submit();
  }, { action });
}

async function setRadioChecked(page, selector) {
  await page.evaluate((sel) => {
    document.querySelector(sel).checked = true;
  }, selector);
}

async function setCheckboxes(page, name, values) {
  // values: array of string values to keep checked; all others unchecked
  await page.evaluate(({ name, values }) => {
    document.querySelectorAll(`input[name="${name}"]`).forEach(cb => {
      cb.checked = values.includes(cb.value);
    });
  }, { name, values });
}

async function openWizard(page) {
  await page.goto('https://www.lxcat.net/home/', { waitUntil: 'domcontentloaded', timeout: 60000 });
  await waitForNav(page, 2500);
  await page.locator('a[href="/data/"]').first().click();
  await waitForNav(page, 3000);
}

async function listDatabases(page) {
  await openWizard(page);
  await setRadioChecked(page, 'input[name=type][value=cs]');
  await submitForm(page, '/data/set_type.php');
  await waitForNav(page, 5000);
  const dbs = await page.evaluate(() => {
    const result = [];
    document.querySelectorAll('input[name="db[]"]').forEach(cb => {
      let el = cb.parentElement, text = '';
      while (el && text.length < 60) { text = el.textContent.trim(); if (text.length > 3) break; el = el.parentElement; }
      result.push({ id: cb.value, name: text.replace(/\s+/g, ' ').substring(0, 60) });
    });
    return result;
  });
  return dbs;
}

async function listSpecies(page, dbKey) {
  const dbId = DB_IDS[dbKey];
  if (!dbId) throw new Error(`Unknown database: ${dbKey}. Use --list-dbs.`);
  await openWizard(page);
  await setRadioChecked(page, 'input[name=type][value=cs]');
  await submitForm(page, '/data/set_type.php');
  await waitForNav(page, 5000);
  await setCheckboxes(page, 'db[]', [dbId]);
  await submitForm(page, '/data/set_databases.php');
  await waitForNav(page, 6000);
  const species = await page.evaluate(() => {
    const result = [];
    document.querySelectorAll('input[name="spec[]"]').forEach(cb => {
      let el = cb.parentElement, text = '';
      while (el && text.length < 60) { text = el.textContent.trim(); if (text.length > 3) break; el = el.parentElement; }
      result.push({ id: cb.value, text: text.replace(/\s+/g, ' ').substring(0, 60) });
    });
    return result;
  });
  return species;
}

async function findSpeciesId(page, speciesName) {
  const all = await page.evaluate(() => {
    const result = [];
    document.querySelectorAll('input[name="spec[]"]').forEach(cb => {
      let el = cb.parentElement, text = '';
      while (el && text.length < 100) { text = el.textContent.trim(); if (text.length > 3) break; el = el.parentElement; }
      result.push({ id: cb.value, text: text.replace(/\s+/g, ' ').trim() });
    });
    return result;
  });
  // Exact match: species label text equals the species name (case-insensitive)
  const matches = all.filter(s => s.text.trim().toUpperCase() === speciesName.trim().toUpperCase());
  if (matches.length === 0) {
    // Fallback: token match on the species name list
    const tokenMatches = all.filter(s => s.text.split(/\s+/).some(t => t.toUpperCase() === speciesName.toUpperCase()));
    // prefer entries whose text is a short label (single token)
    const single = tokenMatches.filter(s => s.text.trim().split(/\s+/).length === 1);
    return single.length > 0 ? single : tokenMatches;
  }
  return matches;
}

/**
 * Main: download cross-sections for a species from a database.
 */
async function downloadCrossSections(dbKey, speciesName, outDir) {
  const dbId = DB_IDS[dbKey];
  if (!dbId) throw new Error(`Unknown database: ${dbKey}. Use --list-dbs or set --db MORGAN/IST-LISBON/...`);

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ userAgent: UA });

  try {
    // Step 1: open wizard, pick cross-section type
    await openWizard(page);
    await setRadioChecked(page, 'input[name=type][value=cs]');
    await submitForm(page, '/data/set_type.php');
    await waitForNav(page, 5000);

    // Step 2: select database
    await setCheckboxes(page, 'db[]', [dbId]);
    await submitForm(page, '/data/set_databases.php');
    await waitForNav(page, 6000);
    console.log('[step2] databases selected:', dbKey, `(id=${dbId})`);

    // Step 3: find and select species
    const matches = await findSpeciesId(page, speciesName);
    if (matches.length === 0) {
      console.error(`[ERROR] Species "${speciesName}" not found in ${dbKey}. Use --list-species --db ${dbKey}.`);
      await browser.close();
      process.exit(1);
    }
    console.log('[step3] species matches:', matches.map(m => `id=${m.id}`).join(', '));
    // pick first exact match by name
    const spId = matches[0].id;
    await setCheckboxes(page, 'spec[]', [spId]);
    await submitForm(page, '/data/set_specB.php');
    await waitForNav(page, 6000);
    // Terms-of-use may appear right after species selection
    await agreeTermsIfNeeded(page);
    await waitForNav(page, 3000);
    // After accepting terms we may be back at set_specB; re-check species selection
    const backAtSpecB = await page.evaluate(() =>
      Array.from(document.querySelectorAll('form')).some(f => f.getAttribute('action') === '/data/set_specB.php'));
    if (backAtSpecB) {
      await setCheckboxes(page, 'spec[]', [spId]);
      await submitForm(page, '/data/set_specB.php');
      await waitForNav(page, 6000);
    }

    // Step 4: select all data groups (if present)
    const hasGroupsForm = await page.evaluate(() =>
      Array.from(document.querySelectorAll('form')).some(f => f.getAttribute('action') === '/data/set_groups.php'));
    if (hasGroupsForm) {
      await page.evaluate(() => {
        const form = Array.from(document.querySelectorAll('form'))
          .find(f => f.getAttribute('action') === '/data/set_groups.php');
        if (!form) throw new Error('set_groups form not found');
        form.querySelectorAll('input[type=checkbox]').forEach(cb => cb.checked = true);
        form.submit();
      });
      await waitForNav(page, 6000);
      console.log('[step4] data groups selected');
      await agreeTermsIfNeeded(page);
      await waitForNav(page, 3000);
      // re-submit groups if returned
      const backAtGroups = await page.evaluate(() =>
        Array.from(document.querySelectorAll('form')).some(f => f.getAttribute('action') === '/data/set_groups.php'));
      if (backAtGroups) {
        await page.evaluate(() => {
          const form = Array.from(document.querySelectorAll('form'))
            .find(f => f.getAttribute('action') === '/data/set_groups.php');
          form.querySelectorAll('input[type=checkbox]').forEach(cb => cb.checked = true);
          form.submit();
        });
        await waitForNav(page, 6000);
      }
    } else {
      console.log('[step4] no set_groups form (skipped)');
    }

    // Step 5: select all processes
    const hasProcsForm = await page.evaluate(() =>
      Array.from(document.querySelectorAll('form')).some(f => f.getAttribute('action') === '/data/set_processes.php'));
    if (hasProcsForm) {
      await page.evaluate(() => {
        const form = Array.from(document.querySelectorAll('form'))
          .find(f => f.getAttribute('action') === '/data/set_processes.php');
        if (!form) throw new Error('set_processes form not found');
        form.querySelectorAll('input[type=checkbox]').forEach(cb => cb.checked = true);
        form.submit();
      });
      await waitForNav(page, 6000);
      console.log('[step5] processes selected');
    }

    // Step 6: agree to terms of use (if we land on terms page)
    await agreeTermsIfNeeded(page);
    await waitForNav(page, 3000);

    // Step 7: resubmit processes -> output page
    const procsFormAgain = await page.evaluate(() =>
      Array.from(document.querySelectorAll('form')).some(f => f.getAttribute('action') === '/data/set_processes.php'));
    if (procsFormAgain) {
      await page.evaluate(() => {
        const form = Array.from(document.querySelectorAll('form'))
          .find(f => f.getAttribute('action') === '/data/set_processes.php');
        if (!form) throw new Error('set_processes form not found');
        form.querySelectorAll('input[type=checkbox]').forEach(cb => cb.checked = true);
        form.submit();
      });
      await waitForNav(page, 8000);
      await agreeTermsIfNeeded(page);
      await waitForNav(page, 4000);
    }

    // Wait for the output page (cache URL). If on output.php (async "preparing data"),
    // poll until it redirects to /cache/<id>/
    console.log('[step7] waiting for data output...');
    await page.waitForURL(/\/cache\//, { timeout: 60000 }).catch(async () => {
      // maybe still on output.php with meta-refresh; reload
      await page.reload({ waitUntil: 'domcontentloaded' }).catch(() => {});
      await waitForNav(page, 10000);
    });
    console.log('[step7] output URL:', page.url());

    // Step 8: fetch txt content
    const txtHref = await page.evaluate(() => {
      const links = Array.from(document.querySelectorAll('a'));
      const a = links.find(a => /^txt$/i.test(a.textContent.trim()))
            || links.find(a => /\.txt/i.test(a.href || ''));
      return a ? a.href : null;
    });
    if (!txtHref) {
      // dump some debug info
      const allLinks = await page.evaluate(() =>
        Array.from(document.querySelectorAll('a')).map(a => a.textContent.trim() + ' => ' + a.href).join('\n'));
      console.error('[DEBUG] output page links:\n' + allLinks);
      throw new Error('TXT download link not found');
    }

    const content = await page.evaluate(async (url) => {
      const r = await fetch(url);
      return await r.text();
    }, txtHref);

    // Save to output dir
    fs.mkdirSync(outDir, { recursive: true });
    const safeName = speciesName.replace(/[^A-Za-z0-9]/g, '_');
    const filePath = path.join(outDir, `${safeName}_${dbKey.toLowerCase()}_xsecs.txt`);
    fs.writeFileSync(filePath, content);
    console.log('[DONE] Saved:', filePath, `(${content.length} chars)`);
    return filePath;
  } finally {
    await browser.close();
  }
}

// ------------------------------------------------------------------
// CLI entry
// ------------------------------------------------------------------
(async () => {
  const args = parseArgs();
  const outDir = args.OUT || path.join(__dirname, '..', '..', 'assets', 'lxcat_raw');

  if (args['LIST-DBS']) {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ userAgent: UA });
    const dbs = await listDatabases(page);
    console.log('Available databases:');
    dbs.forEach(d => console.log(`  ${d.id.padEnd(5)} ${d.name}`));
    await browser.close();
    return;
  }

  if (args['LIST-SPECIES']) {
    const dbKey = (args.DB || 'MORGAN').toUpperCase();
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ userAgent: UA });
    const species = await listSpecies(page, dbKey);
    console.log(`Species in ${dbKey}:`);
    species.forEach(s => console.log(`  ${s.id.padEnd(6)} ${s.text}`));
    await browser.close();
    return;
  }

  const dbKey = (args.DB || 'MORGAN').toUpperCase();
  const species = args.SPECIES;
  if (!species) {
    console.log('Usage:');
    console.log('  node lxcat_download.js --db MORGAN --species SiH4 [--out DIR]');
    console.log('  node lxcat_download.js --list-dbs');
    console.log('  node lxcat_download.js --list-species --db MORGAN');
    process.exit(1);
  }

  await downloadCrossSections(dbKey, species, outDir);
})();
