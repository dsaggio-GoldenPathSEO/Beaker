/**
 * Classify all leads by business type:
 *   Local Service — target (plumber, roofer, landscaper)
 *   Chain / Franchise — reject (Ace Hardware, NAPA)
 *   Retail / Ecommerce — reject (ships products, not local service)
 *   Unknown — flag for review
 *
 * Uses name/industry heuristics first, then fetches websites for uncertain ones.
 *
 * Usage: node scripts/classify-leads.js
 */

const fs = require('fs');
const path = require('path');
const https = require('https');
const http = require('http');

const LEADS_FILE = path.join(__dirname, '..', 'data', 'leads.json');

function readJSON(fp) {
  if (!fs.existsSync(fp)) return [];
  try { return JSON.parse(fs.readFileSync(fp, 'utf-8')); } catch { return []; }
}

function writeJSON(fp, data) {
  fs.writeFileSync(fp, JSON.stringify(data, null, 2), 'utf-8');
}

// Known chains/franchises to reject
const CHAIN_NAMES = [
  'ace hardware', 'ace hardward', 'pnc bank', 'napa', 'goodwill', 'mr. hero',
  'mr hero', 'giant eagle', 'circle k', 'st. vincent de paul', 'pnc',
  'state farm', 'geico', 'progressive', 'nationwide', 'mcdonald', 'burger king',
  'wendy', 'taco bell', 'dunkin', 'starbucks', 'subway', 'domino', 'pizza hut',
  'wal-mart', 'walmart', 'target', 'kroger', 'home depot', 'lowes', 'lowe\'s',
  'menards', 'aldi', 'dollar general', 'dollar tree', 'family dollar',
  'cvs', 'walgreens', 'rite aid', 'verizon', 'at&t', 'tmobile', 't-mobile',
  'comcast', 'spectrum', 'cox', // Amish-owned but could be local
];

// Business names suggesting ecommerce / retail
const RETAIL_NAMES = [
  'supply', 'store', 'shop', 'marketplace', 'online', 'shipping', 'wholesale',
  'boutique', 'furniture', 'appliance', 'electronic',
];

// Strong local service signals — these are our targets
const LOCAL_INDUSTRIES = [
  'Roofing', 'Concrete & Paving', 'Tree & Landscape', 'Excavation & Septic',
  'Plumbing', 'Electrical', 'HVAC', 'Painting', 'Remodeling & Construction',
  'Handyman Services', 'Cleaning Services', 'Masonry', 'Flooring', 'Glass & Windows',
  'Junk Removal', 'Home Inspection', 'Pest Control',
];

function classifyByHeuristics(lead) {
  const name = (lead.businessName || '').toLowerCase();
  const industry = (lead.industry || lead.category || '').toLowerCase();
  const notes = (lead.notes || '').toLowerCase();
  const combined = `${name} ${industry} ${notes}`;

  // Check chain names
  for (const chain of CHAIN_NAMES) {
    if (name.includes(chain)) return { type: 'Chain / Franchise', confidence: 'high', reason: `Matched chain name: ${chain}` };
  }

  // Check for auto service chains
  if (combined.includes('naapa') || combined.includes('goodyear') || combined.includes('firestone') || combined.includes('mavis') || combined.includes('monro')) {
    return { type: 'Chain / Franchise', confidence: 'high', reason: 'Auto service chain' };
  }

  // Known retail chains in dataset
  if (name.includes('ace hardware')) return { type: 'Chain / Franchise', confidence: 'high', reason: 'Hardware chain' };

  // Check local service industries
  for (const ind of LOCAL_INDUSTRIES) {
    if (industry === ind.toLowerCase()) {
      return { type: 'Local Service', confidence: 'high', reason: `Industry: ${ind}` };
    }
  }

  // Ecommerce signals in name
  for (const word of RETAIL_NAMES) {
    if (combined.includes(word)) {
      return { type: 'Retail / Ecommerce', confidence: 'medium', reason: `Keyword: ${word}` };
    }
  }

  return { type: 'Unknown', confidence: 'low', reason: 'Need website check' };
}

function fetchWebsite(url) {
  return new Promise((resolve) => {
    if (!url) return resolve('');
    
    let u = url.trim();
    if (!u.startsWith('http')) u = 'https://' + u;
    
    const client = u.startsWith('https') ? https : http;
    const req = client.get(u, { timeout: 4000, headers: { 'User-Agent': 'Mozilla/5.0 (compatible; GoldenPathSEO/1.0)' } }, (res) => {
      let data = '';
      const timer = setTimeout(() => { req.destroy(); resolve(''); }, 3000);
      res.on('data', chunk => {
        data += chunk;
        if (data.length > 3000) { clearTimeout(timer); req.destroy(); resolve(data.toLowerCase()); }
      });
      res.on('end', () => { clearTimeout(timer); resolve(data.toLowerCase()); });
    });
    req.on('error', () => resolve(''));
    req.on('timeout', () => { req.destroy(); resolve(''); });
  });
}

function classifyFromWebpage(html, lead) {
  if (!html || html.length < 50) return { type: 'Local Service', confidence: 'low', reason: 'No HTML fetched — assuming local service' };

  const signals = {
    ecommerce: 0,
    chainStore: 0,
    localService: 0,
  };

  // Ecommerce signals
  if (html.includes('add to cart') || html.includes('shopping cart') || html.includes('checkout now') || html.includes('buy now')) {
    signals.ecommerce += 3;
  }
  if ((html.match(/cart/g) || []).length > 5) signals.ecommerce += 2;
  if (html.includes('shop now') || html.includes('view cart') || html.includes('my cart')) signals.ecommerce += 2;
  if (html.includes('products') && html.includes('pricing')) signals.ecommerce += 1;
  if (html.includes('free shipping') || html.includes('order online')) signals.ecommerce += 2;

  // Chain/store signals
  if (html.includes('find a store') || html.includes('locations') || html.includes('find a location')) signals.chainStore += 2;
  if ((html.match(/location/g) || []).length > 3) signals.chainStore += 2;
  if (html.includes('franchise') || html.includes('become a franchise')) signals.chainStore += 3;
  if (html.includes('our stores') || html.includes('store locator')) signals.chainStore += 2;

  // Local service signals
  const city = (lead.city || '').toLowerCase();
  if (city && html.includes(city)) signals.localService += 3;
  if (html.includes('serving') && html.includes('area')) signals.localService += 2;
  if (html.includes('call today') || html.includes('schedule') || html.includes('free estimate')) signals.localService += 2;
  if (html.includes('service area') || html.includes('we serve')) signals.localService += 2;
  if (html.includes('licensed') || html.includes('insured') || html.includes('bonded')) signals.localService += 2;
  if (html.includes('local') && html.includes('business')) signals.localService += 1;
  if (html.includes('get a quote') || html.includes('request quote')) signals.localService += 2;
  if (html.includes('about us') && html.includes('years')) signals.localService += 1;

  // Chain names in HTML
  for (const chain of CHAIN_NAMES) {
    if (html.includes(chain)) {
      signals.chainStore += 2;
      break;
    }
  }

  // Determine type
  if (signals.ecommerce >= 4 && signals.ecommerce > signals.localService) {
    return { type: 'Retail / Ecommerce', confidence: 'medium', reason: `Ecommerce signals (${signals.ecommerce}) > local (${signals.localService})` };
  }
  if (signals.chainStore >= 4 && signals.chainStore > signals.localService) {
    return { type: 'Chain / Franchise', confidence: 'medium', reason: `Chain signals (${signals.chainStore})` };
  }
  if (signals.localService >= 3) {
    return { type: 'Local Service', confidence: 'high', reason: `Local service signals (${signals.localService})` };
  }

  return { type: 'Local Service', confidence: 'low', reason: `Mixed signals — ecom:${signals.ecommerce} chain:${signals.chainStore} local:${signals.localService}` };
}

async function main() {
  console.log('\n  🏷 Classifying leads by business type\n');

  const leads = readJSON(LEADS_FILE);
  console.log(`     Total leads: ${leads.length}\n`);

  let localCount = 0;
  let chainCount = 0;
  let retailCount = 0;
  let unknownCount = 0;
  let fetchedCount = 0;

  for (let i = 0; i < leads.length; i++) {
    const lead = leads[i];
    const result = classifyByHeuristics(lead);
    
    if (result.confidence === 'high') {
      lead.businessType = result.type;
      lead.classificationNote = result.reason;
      if (result.type === 'Local Service') localCount++;
      else if (result.type === 'Chain / Franchise') chainCount++;
      else if (result.type === 'Retail / Ecommerce') retailCount++;
      continue;
    }

    // Low confidence — fetch website
    if (lead.website) {
      process.stdout.write(`  [${i + 1}/${leads.length}] Fetching ${lead.website}... `);
      const html = await fetchWebsite(lead.website);
      fetchedCount++;
      const webResult = classifyFromWebpage(html, lead);
      lead.businessType = webResult.type;
      lead.classificationNote = webResult.reason;
      console.log(webResult.type);
    } else {
      // No website — they're a prime local service prospect (tier 1 from our model)
      lead.businessType = 'Local Service';
      lead.classificationNote = 'No website found — local service prospect';
      console.log(`  [${i + 1}/${leads.length}] ${lead.businessName} — No website, classified as Local Service`);
    }

    if (lead.businessType === 'Local Service') localCount++;
    else if (lead.businessType === 'Chain / Franchise') chainCount++;
    else if (lead.businessType === 'Retail / Ecommerce') retailCount++;
    else unknownCount++;

    // Small delay to avoid rate limiting
    if (fetchedCount % 5 === 0 && fetchedCount > 0) {
      await new Promise(r => setTimeout(r, 1000));
    }
  }

  writeJSON(LEADS_FILE, leads);

  console.log(`\n  ─────────────────────────────────────`);
  console.log(`  ✅ Classification complete`);
  console.log(`     ${fetchedCount} websites fetched`);
  console.log(`\n  Results:`);
  console.log(`     🟢 Local Service: ${localCount}`);
  console.log(`     🟡 Unknown: ${unknownCount}`);
  console.log(`     🔴 Chain / Franchise: ${chainCount}`);
  console.log(`     🔴 Retail / Ecommerce: ${retailCount}`);
  console.log(`\n  → ${localCount} qualified leads ready for outreach\n`);
}

main().catch(e => console.error('  ❌', e.message));