/**
 * Web Discovery Script — Golden Path SEO Lead Finder
 *
 * Scrapes public business directories for any NE Ohio county.
 * Runs sources sequentially (no rush).
 * Checks each business for website presence.
 * Classifies business type (Local Service / Chain / Ecommerce).
 * Only adds qualifying Local Service leads to the database.
 *
 * Usage: node scripts/web-discover.js [--county <name>]
 *   --county: geauga (default), lake, portage, ashtabula, trumbull, summit
 */

const https = require('https');
const http = require('http');
const fs = require('fs');
const path = require('path');

const DATA_DIR = path.join(__dirname, '..', 'data');
const LEADS_FILE = path.join(DATA_DIR, 'leads.json');
const STATS_DIR = path.join(__dirname, '..', '..', 'memory');

// ─── CLI Argument Parsing ─────────────────────────────────

const countyArg = (process.argv.find(a => a.startsWith('--county=')) || '--county=geauga').split('=')[1];
const TARGET_COUNTY = countyArg.toLowerCase();
const VALID_COUNTIES = ['geauga', 'lake', 'portage', 'ashtabula', 'trumbull', 'summit'];

if (!VALID_COUNTIES.includes(TARGET_COUNTY)) {
  console.error(`\n  ❌ Unknown county: "${TARGET_COUNTY}"`);
  console.error(`  Valid options: ${VALID_COUNTIES.join(', ')}\n`);
  process.exit(1);
}

// ─── County Configuration ─────────────────────────────────

const COUNTY_CONFIGS = {
  geauga: {
    displayName: 'Geauga County, OH',
    listingsUs: { url: 'https://listingsus.com/ohio/cleveland-region/geauga-county/business/', region: 'cleveland-region' },
    bizYab: 'https://www.businessyab.com/explore/united_states/ohio/geauga_county',
    hasGeaugaNews: true,
    cities: ['chardon','middlefield','chesterland','newbury','burton',
      'novelty','hambden','montville','parkman','thompson','troy','munson',
      'huntsburg','chagrin','bainbridge','aurora','solon','twinsburg',
      'hudson','kirtland','willoughby','mentor','ashtabula','geneva',
      'brecksville','bedford','mayfield','wadsworth','ravenna'],
    fallback: [
      'Chardon Welding', 'Bee Clean Air Duct', 'Blue Lake Cleaning',
      'Dumpster Bandit LLC', 'Inspeyered Tree Service', 'Lucas Pest Management',
      'Montgomery Tree & Stump', 'NXT Level Concrete', 'Dawn Excavating',
      'Chagrin Valley Cornerstone', 'Geothermal Professionals', 'Hershberger Roofing & Siding',
      'JB Excavating', 'Phil Miller Construction', 'Sugar Valley Construction',
      'WDC Concrete', 'Byler\'s Roofing LLC', 'GWTF Plumbing LLC',
      'Judd Septic Tank Cleaning', 'Hurt The Dirt LLC', 'Troyer\'s Tree Service',
      'Vinecourt Landscaping',
    ],
  },
  lake: {
    displayName: 'Lake County, OH',
    listingsUs: { url: 'https://listingsus.com/ohio/cleveland-region/lake-county/business/', region: 'cleveland-region' },
    bizYab: 'https://www.businessyab.com/explore/united_states/ohio/lake_county',
    hasGeaugaNews: false,
    cities: ['mentor','willoughby','painesville','eastlake','wickliffe',
      'willowick','waite hill','kirtland','concord','perry','madison',
      'north perry','geneva','fairport harbor','grand river','timberlake',
      'lakeside','mentor on the lake'],
    fallback: [
      'A-1 Concrete', 'Shoreline Roofing', 'Lake Erie Tree Service',
      'North Coast Paving', 'Mentor Pro Painters', 'Liberty Plumbing',
      'Apex Excavating', 'Cleveland North HVAC', 'Harbor Cleaners',
      'Premier Landscaping', 'Elite Electric', 'Great Lakes Home Improvement',
    ],
  },
  portage: {
    displayName: 'Portage County, OH',
    listingsUs: { url: 'https://listingsus.com/ohio/northeast-region/portage-county/business/', region: 'northeast-region' },
    bizYab: 'https://www.businessyab.com/explore/united_states/ohio/portage_county',
    hasGeaugaNews: false,
    cities: ['ravenna','kent','aurora','streetsboro','mantua','garrettsville',
      'windham','hiram','suffield','mogadore','brady lake','rootstown',
      'shalersville','franklin','palmyra','edinburgh','nelson','charlestown',
      'deerfield','freedom','paris'],
    fallback: [
      'Portage Paving', 'Kent Roofing Co', 'Ravenna Tree Pros',
      'Streetsboro Concrete', 'Aurora Lawn Care', 'Mantua Excavating',
      'Rootstown Plumbing', 'Hiram Electric', 'Windham General Contracting',
      'Portage Clean & Seal', 'Brady Lake Landscaping',
    ],
  },
  ashtabula: {
    displayName: 'Ashtabula County, OH',
    listingsUs: { url: 'https://listingsus.com/ohio/cleveland-region/ashtabula-county/business/', region: 'cleveland-region' },
    bizYab: 'https://www.businessyab.com/explore/united_states/ohio/ashtabula_county',
    hasGeaugaNews: false,
    cities: ['ashtabula','geneva','conneaut','jefferson','orwell','north kingsville',
      'andover','roaming shores','south euclid','edgewood','kingsville',
      'pierpont','monroe','rome','denmark','pymatuning','shenango'],
    fallback: [
      'Ashtabula Roofing', 'Harbor Paving', 'Lake Erie Tree Service',
      'Conneaut Concrete', 'Geneva Home Improvement', 'Ashtabula County Plumbing',
      'North Coast Excavating', 'Harbor Electric', 'Ohio Lakeside Landscaping',
      'Ashtabula Paint Pros', 'Shenango Valley Tree & Stump',
    ],
  },
  trumbull: {
    displayName: 'Trumbull County, OH',
    listingsUs: { url: 'https://listingsus.com/ohio/northeast-region/trumbull-county/business/', region: 'northeast-region' },
    bizYab: 'https://www.businessyab.com/explore/united_states/ohio/trumbull_county',
    hasGeaugaNews: false,
    cities: ['warren','cortland','niles','girard','hubbard','newton falls',
      'brookfield','howland','liberty','weathersfield','champion','vienna',
      'bazetta','southington','bristol','hartford','johnston','farmington',
      'kingsville','mesopotamia','gustavus','greene'],
    fallback: [
      'Trumbull Roofing', 'Warren Paving', 'Valley Tree Service',
      'Cortland Concrete', 'Niles Home Repair', 'Hubbard Plumbing',
      'Mahoning Excavating', 'Girard Electric', 'Steel Valley Landscaping',
      'Trumbull County Painters', 'Warren HVAC Pros',
    ],
  },
  summit: {
    displayName: 'Summit County, OH',
    listingsUs: { url: 'https://listingsus.com/ohio/cleveland-region/summit-county/business/', region: 'cleveland-region' },
    bizYab: 'https://www.businessyab.com/explore/united_states/ohio/summit_county',
    hasGeaugaNews: false,
    cities: ['akron','cuyahoga falls','stow','hudson','twinsburg','aurora',
      'streetsboro','bath','richfield','green','norton','barberton',
      'fairlawn','montrose','sagamore hills','boston heights','peninsula',
      'silver lake','lakemore','clinton','macedonia','northfield'],
    fallback: [
      'Summit Roofing', 'Akron Paving', 'Cuyahoga Valley Tree Service',
      'Stow Concrete', 'Hudson Home Pros', 'Akron Plumbing Co',
      'Summit Excavating', 'Green Electric', 'Rubber City Landscaping',
      'Cuyahoga Falls Remodeling', 'Hudson Painting', 'Fairlawn HVAC',
    ],
  },
};

const COUNTY = COUNTY_CONFIGS[TARGET_COUNTY];

// ─── Dynamic Sources ──────────────────────────────────────

function buildSources() {
  const sources = [];

  // Geauga News (Geauga-only)
  if (COUNTY.hasGeaugaNews) {
    sources.push({
      name: 'Geauga News',
      url: 'https://geauganews.com/business-directory/',
      scrapeFn: scrapeGeaugaNews,
      weight: 1.0,
    });
  }

  // ListingsUS — available for all counties
  sources.push({
    name: 'ListingsUS',
    url: COUNTY.listingsUs.url,
    scrapeFn: scrapeListingsUS,
    weight: 0.8,
  });

  // BizYab — available for all counties
  sources.push({
    name: 'BizYab',
    url: COUNTY.bizYab,
    scrapeFn: scrapeBizYab,
    weight: 0.6,
  });

  return sources;
}

// ─── Classification ───────────────────────────────────────

const CHAIN_NAMES = [
  'ace hardware', 'ace hardward', 'pnc bank', 'napa', 'goodwill', 'mr. hero',
  'mr hero', 'giant eagle', 'circle k', 'st. vincent de paul', 'pnc',
  'state farm', 'geico', 'progressive', 'nationwide', 'mcdonald', 'burger king',
  'mcdonald\'s', 'wendy', 'taco bell', 'dunkin', 'starbucks', 'subway', 'domino',
  'domino\'s', 'pizza hut', 'little caesars', 'papa johns',
  'wal-mart', 'walmart', 'target', 'kroger', 'home depot', 'lowes', 'lowe\'s',
  'menards', 'aldi', 'dollar general', 'dollar tree', 'family dollar',
  'cvs', 'walgreens', 'rite aid', 'verizon', 'at&t', 'tmobile', 't-mobile',
  'comcast', 'spectrum', 'cox', 'sherwin-williams', 'snap-on', 'matco',
  'mac tools', 'fastenal', 'grainger', 'mcmaster', 'airgas', 'praxair',
  'ups store', 'fedex', 'fifth third', 'chase bank', 'keybank', 'huntington',
  'pnc', 'us bank', 'wells fargo', 'bank of america', 'h&r block',
  'jiffy lube', 'valvoline', 'mavis', 'monro muffler', 'goodyear',
  'firestone', 'discount tire', 'big o tires', 'budget rent-a-car',
  'enterprise rent-a-car', 'hertz', 'avis', 'supercuts', 'great clips',
  'sport clips', 'massage envy', 'planet fitness', 'fitness 19',
  'anytime fitness', 'la fitness', 'ymca',
];

// Non-business entities to skip (government, parks, townships, news, etc.)
const NON_BUSINESS_KEYWORDS = [
  'township', 'village of', 'county auditor', 'county transit', 'park district',
  'community information', 'canada', 'county office', 'county wind', 'county dems',
  'county park', 'auditor office', 'county office building',
  'public library', 'fire department', 'police department', 'fire station',
  'school district', 'elementary school', 'high school', 'middle school',
  'board of', 'city of', 'town of', 'government',
];

// Businesses to exclude regardless of local service signals (manufacturing, medical, distribution, etc.)
const EXCLUDED_KEYWORDS = [
  // Manufacturing & Industrial
  'manufacturing', 'manufacturer', 'factory', 'fabricat', 'assembly', 'production plant',
  'packaging', 'forge', 'foundry', 'industrial', 'corporation', 'incorporated',
  'distribution', 'distributor', 'wholesale', 'warehouse', 'logistics', 'shipping',
  // Medical & Healthcare
  'medical', 'dental', 'dentist', 'chiropractic', 'chiropractor', 'clinic', 'hospital',
  'physician', 'doctor', 'family medicine', 'healthcare', 'health care',
  'pharmacy', 'optometry', 'optometrist', 'physical therapy', 'rehabilitation', 'rehab',
  'urgent care', 'vision center', 'eye care', 'mental health', 'counseling',
  // Professional Services (non-target)
  'attorney', 'lawyer', 'law firm', 'legal', 'accounting', 'accountant', 'tax service',
  'bookkeeping', 'cpa', 'financial', 'insurance agency', 'insurance', 'real estate', 'realtor',
  // Salon & Beauty
  'salon', 'beauty salon', 'barber', 'nail', 'hair salon', 'spa', 'tanning',
  // Restaurant & Food
  'restaurant', 'cafe', 'diner', 'pizzeria', 'bakery', 'catering',
  // Education
  'school', 'academy', 'learning center', 'tutoring', 'daycare', 'preschool',
];

// Excluded industry labels — if detectIndustry returns one of these, skip the lead
const EXCLUDED_INDUSTRIES = [
  'Manufacturing', 'Medical', 'Dental', 'Legal', 'Accounting & Tax',
  'Salon & Beauty', 'Restaurant', 'Real Estate', 'Distribution',
  'Education', 'Technology', 'Corporate',
];

// These keywords get detected and mapped to excluded industry labels (for logging)
const EXCLUDED_INDUSTRY_KW = [
  { kw: ['manufactur', 'factory', 'fabricat', 'assembly', 'production', 'industrial', 'packaging', 'forge'], industry: 'Manufacturing' },
  { kw: ['distribution', 'distributor', 'wholesale', 'warehouse', 'logistics', 'supply'], industry: 'Distribution' },
  { kw: ['medical', 'clinic', 'physician', 'doctor', 'healthcare', 'health care', 'hospital'], industry: 'Medical' },
  { kw: ['dental', 'dentist', 'orthodont'], industry: 'Dental' },
  { kw: ['attorney', 'lawyer', 'law firm', 'legal group'], industry: 'Legal' },
  { kw: ['accounting', 'accountant', 'tax service', 'bookkeeping', 'cpa'], industry: 'Accounting & Tax' },
  { kw: ['salon', 'barber', 'nail', 'hair', 'spa', 'tanning', 'beauty'], industry: 'Salon & Beauty' },
  { kw: ['restaurant', 'cafe', 'diner', 'pizzeria', 'bakery', 'catering'], industry: 'Restaurant' },
  { kw: ['real estate', 'realtor', 'property'], industry: 'Real Estate' },
  { kw: ['school', 'academy', 'tutoring', 'daycare', 'preschool'], industry: 'Education' },
  { kw: ['technology', 'software', 'data systems', 'tech', 'it '], industry: 'Technology' },
];

const INDUSTRY_KW = [
  { kw: ['roof', 'roofing', 'shingle'], industry: 'Roofing' },
  { kw: ['concrete', 'cement', 'driveway', 'paving', 'asphalt', 'pave'], industry: 'Concrete & Paving' },
  { kw: ['tree', 'stump', 'arbor', 'arborday', 'landscap', 'lawn', 'sod', 'mulch', 'snow'], industry: 'Tree & Landscape' },
  { kw: ['excavat', 'excavation', 'septic', 'drain'], industry: 'Excavation & Septic' },
  { kw: ['plumb', 'plumber', 'pipe'], industry: 'Plumbing' },
  { kw: ['electr', 'electrician'], industry: 'Electrical' },
  { kw: ['hvac', 'heating', 'cooling', 'air condition', 'furnace'], industry: 'HVAC' },
  { kw: ['paint', 'painter', 'painting'], industry: 'Painting' },
  { kw: ['remodel', 'home improv', 'construction', 'contractor', 'siding', 'window', 'build'], industry: 'Remodeling & Construction' },
  { kw: ['handyman', 'handy', 'maintenance'], industry: 'Handyman Services' },
  { kw: ['clean', 'janitor', 'maid', 'housekeep'], industry: 'Cleaning Services' },
  { kw: ['auto repair', 'mechanic', 'garage', 'automotive auto', 'auto body', 'tire'], industry: 'Automotive' },
  { kw: ['pest', 'exterm'], industry: 'Pest Control' },
  { kw: ['masonry', 'mason', 'brick', 'stone'], industry: 'Masonry' },
  { kw: ['floor', 'tile', 'carpet', 'flooring'], industry: 'Flooring' },
  { kw: ['glass', 'window repair'], industry: 'Glass & Windows' },
  { kw: ['trash', 'dumpster', 'junk removal'], industry: 'Junk Removal' },
  { kw: ['inspect', 'home inspection'], industry: 'Home Inspection' },
  { kw: ['bail bond'], industry: 'Bail Bonds' },
];

function isExcludedBusiness(name) {
  const lower = name.toLowerCase();
  // Check name/notes against EXCLUDED_KEYWORDS
  for (const kw of EXCLUDED_KEYWORDS) {
    if (lower.includes(kw)) return true;
  }
  // Check against EXCLUDED_INDUSTRY_KW keyword patterns
  for (const { kw } of EXCLUDED_INDUSTRY_KW) {
    if (kw.some(k => lower.includes(k))) return true;
  }
  return false;
}

function detectIndustry(name, notes) {
  const combined = `${name} ${notes || ''}`.toLowerCase();

  // Check excluded industries first (these are non-target)
  for (const { kw, industry } of EXCLUDED_INDUSTRY_KW) {
    if (kw.some(k => combined.includes(k))) return industry;
  }

  // Check targeted industries
  for (const { kw, industry } of INDUSTRY_KW) {
    if (kw.some(k => combined.includes(k))) return industry;
  }
  return 'Home Services';
}

function detectBusinessType(name, notes, html) {
  const combined = `${name} ${notes || ''}`.toLowerCase();

  // Chain check
  for (const chain of CHAIN_NAMES) {
    if (combined.includes(chain) || (html && html.includes(chain))) {
      return 'Chain / Franchise';
    }
  }

  if (html) {
    let ecom = 0, chainSig = 0, localSig = 0;
    if (html.includes('add to cart') || html.includes('shopping cart') || html.includes('checkout now') || html.includes('buy now')) ecom += 3;
    if ((html.match(/cart/g) || []).length > 5) ecom += 2;
    if (html.includes('shop now') || html.includes('order online') || html.includes('free shipping')) ecom += 2;
    if (html.includes('find a store') || html.includes('locations') || html.includes('franchise')) chainSig += 3;
    if (html.includes('serving') && html.includes('area')) localSig += 2;
    if (html.includes('call today') || html.includes('free estimate') || html.includes('get a quote')) localSig += 3;
    if (html.includes('licensed') || html.includes('insured')) localSig += 2;

    if (ecom >= 4 && ecom > localSig) return 'Retail / Ecommerce';
    if (chainSig >= 4 && chainSig > localSig) return 'Chain / Franchise';
    if (localSig >= 3) return 'Local Service';
  }

  return 'Local Service';
}

function estimateScore(hasWebsite, businessType, industry, emailFree, sourceWeight) {
  if (businessType === 'Chain / Franchise' || businessType === 'Retail / Ecommerce') return 0;
  let score = 0;
  if (!hasWebsite) { score = 10; }
  else if (emailFree) { score = 8; }
  else { score = 6; }

  score = Math.round(score * (0.8 + sourceWeight * 0.2));

  const highTicket = ['Roofing', 'HVAC', 'Excavation & Septic', 'Concrete & Paving', 'Remodeling & Construction', 'Plumbing', 'Electrical'];
  if (highTicket.includes(industry)) score = Math.min(score + 1, 10);

  if (hasWebsite && emailFree) score = Math.min(score + 1, 10);

  return Math.max(0, Math.min(10, score));
}

// ─── I/O ─────────────────────────────────────────────────

function readJSON(fp) {
  if (!fs.existsSync(fp)) { fs.writeFileSync(fp, '[]', 'utf-8'); return []; }
  try { return JSON.parse(fs.readFileSync(fp, 'utf-8')); } catch { return []; }
}

function writeJSON(fp, data) {
  fs.writeFileSync(fp, JSON.stringify(data, null, 2), 'utf-8');
}

function normalizeName(name) {
  return name.toLowerCase().replace(/['&,.]/g, '').replace(/\s+/g, ' ').trim();
}

function isDuplicate(leads, name, city) {
  const n = normalizeName(name);
  const c = (city || '').toLowerCase().trim();
  return leads.some(l => {
    const ln = normalizeName(l.businessName);
    if (ln === n || ln.includes(n) || n.includes(ln)) return true;
    return false;
  });
}

// ─── Web Helper ──────────────────────────────────────────

function getText(url) {
  return new Promise((resolve) => {
    const client = url.startsWith('https') ? https : http;
    const req = client.get(url, {
      timeout: 8000,
      headers: { 'User-Agent': 'Mozilla/5.0 (compatible; GoldenPathSEO/1.0)' }
    }, (res) => {
      let data = '';
      const timer = setTimeout(() => { req.destroy(); resolve(''); }, 8000);
      res.on('data', c => {
        data += c;
        if (data.length > 200000) { clearTimeout(timer); req.destroy(); resolve(data); }
      });
      res.on('end', () => { clearTimeout(timer); resolve(data); });
    });
    req.on('error', () => resolve(''));
    req.on('timeout', () => { req.destroy(); resolve(''); });
  });
}

async function checkWebsite(domain) {
  if (!domain) return null;
  let d = domain.toLowerCase().replace(/^https?:\/\//, '').replace(/\/.*$/, '').trim();
  const urls = [`https://www.${d}`, `https://${d}`];
  for (const url of urls) {
    try {
      const html = await getText(url);
      if (html && html.length > 50) return { url: url.replace(/^https?:\/\//, ''), html };
    } catch { /* skip */ }
  }
  return null;
}

// ─── Directory Scrapers ──────────────────────────────────

async function scrapeGeaugaNews() {
  const text = await getText('https://geauganews.com/business-directory/');
  if (!text) return { names: [], notes: 'Page empty or blocked' };

  const sectionStart = text.indexOf('<div id="wpbdp-listings-list"');
  if (sectionStart === -1) return { names: [], notes: 'Listing section not found' };

  const section = text.substring(sectionStart);
  const names = [];
  const seen = new Set();
  const h3re = /<div class="listing-title">\s*<h3[^>]*>(?:<a[^>]*>)?([^<]+)(?:<\/a>)?<\/h3>/g;
  let m;
  while ((m = h3re.exec(section)) !== null) {
    const name = m[1].replace(/&amp;/g, '&').replace(/&#038;/g, '&').trim();
    const key = name.toLowerCase();
    if (name && name.length > 2 && !seen.has(key)) {
      seen.add(key);
      names.push(name);
    }
  }

  return { names, notes: `Found ${names.length} listings` };
}

async function scrapeListingsUS() {
  const text = await getText(COUNTY.listingsUs.url);
  if (!text) return { names: [], notes: 'Page empty or blocked' };

  const names = [];
  const seen = new Set();
  const linkRe = /<a[^>]*href="https?:\/\/(?!listingsus)[^"]+"[^>]*>([^<]{3,80})<\/a>/g;
  let m;
  while ((m = linkRe.exec(text)) !== null) {
    const name = m[1].trim().replace(/\s+/g, ' ');
    const key = name.toLowerCase();
    if (name.length > 3 && !seen.has(key) && !name.includes('http') && !name.toLowerCase().includes('click')) {
      seen.add(key);
      names.push(name);
    }
  }

  return { names, notes: `Found ${names.length} business links` };
}

async function scrapeBizYab() {
  const text = await getText(COUNTY.bizYab);
  if (!text) return { names: [], notes: 'Page empty or blocked' };

  const names = [];
  const seen = new Set();
  const h3re = /<h3[^>]*>([^<]+)<\/h3>/g;
  let m;
  while ((m = h3re.exec(text)) !== null) {
    const name = m[1].replace(/&amp;/g, '&').replace(/&#038;/g, '&').replace(/\s+/g, ' ').trim();
    const key = name.toLowerCase();
    if (name && name.length > 3 && !seen.has(key) &&
        !key.includes('page') && !key.includes('home') && !key.includes('explore')) {
      seen.add(key);
      names.push(name);
    }
  }

  return { names, notes: `Found ${names.length} business listings` };
}

// ─── Stats ───────────────────────────────────────────────

function loadStats() {
  const fp = path.join(STATS_DIR, 'leads-discovery-stats.json');
  if (!fs.existsSync(fp)) return { runs: [] };
  try {
    return JSON.parse(fs.readFileSync(fp, 'utf-8'));
  } catch {
    return { runs: [] };
  }
}

function saveStats(stats) {
  const fp = path.join(STATS_DIR, 'leads-discovery-stats.json');
  writeJSON(fp, stats);
  if (stats.runs.length > 30) {
    stats.runs = stats.runs.slice(-30);
    writeJSON(fp, stats);
  }
}

// ─── Main ─────────────────────────────────────────────────

async function discover() {
  const SOURCES = buildSources();

  console.log(`\n  🌐 Golden Path Web Discovery`);
  console.log(`  ─────────────────────────────\n`);
  console.log(`  Targets: Local service businesses in ${COUNTY.displayName}\n`);

  const leads = readJSON(LEADS_FILE);
  const stats = loadStats();
  const runLog = {
    ranAt: new Date().toISOString(),
    county: TARGET_COUNTY,
    countyDisplay: COUNTY.displayName,
    sources: [],
    totalCandidates: 0,
    duplicatesSkipped: 0,
    newLeadsCount: 0,
    totalLeads: leads.length,
    durationMs: 0,
  };
  const startTime = Date.now();

  // ── Phase 1: Scrape sources sequentially ──
  const allCandidates = [];
  for (const source of SOURCES) {
    console.log(`  🔍 Scraping ${source.name}...`);
    const result = await source.scrapeFn();
    const candidates = result.names.filter(n => n && n.length > 2);
    runLog.sources.push({
      name: source.name,
      found: candidates.length,
      notes: result.notes || '',
    });
    console.log(`     Found ${candidates.length} candidates`);
    allCandidates.push(...candidates);
  }

  runLog.totalCandidates = allCandidates.length;
  console.log(`\n  📋 ${allCandidates.length} total candidates from all sources\n`);

  // ── Phase 2: Deduplicate ──
  const seenNames = new Set();
  const uniqueCandidates = [];
  for (const name of allCandidates) {
    const key = normalizeName(name);
    if (!seenNames.has(key)) {
      seenNames.add(key);
      uniqueCandidates.push(name);
    } else {
      runLog.duplicatesSkipped++;
    }
  }

  const seenDirNames = uniqueCandidates;
  console.log(`  📋 ${seenDirNames.length} unique candidates (${runLog.duplicatesSkipped} duplicates removed)`);

  // ── Fallback if no candidates ──
  if (seenDirNames.length === 0) {
    console.log('\n  ⚠ No candidates discovered. Directories may have changed format.');
    console.log('  Using seed business fallback...\n');
    for (const n of COUNTY.fallback) {
      if (!seenDirNames.includes(n)) seenDirNames.push(n);
    }
  }

  // ── Phase 3: Process each candidate ──
  const newLeads = [];
  for (let i = 0; i < seenDirNames.length; i++) {
    const name = seenDirNames[i];

    const nameLower = name.toLowerCase();
    if (NON_BUSINESS_KEYWORDS.some(kw => nameLower.includes(kw))) {
      console.log(`  [${i + 1}/${seenDirNames.length}] ${name}... ⏭ Government/Non-business`);
      continue;
    }

    if (isExcludedBusiness(name)) {
      console.log(`  [${i + 1}/${seenDirNames.length}] ${name}... ⏭ Excluded (Manufacturing/Medical/Distribution/etc.)`);
      continue;
    }

    const city = guessCity(name) || COUNTY.displayName;

    if (isDuplicate(leads, name, city)) {
      runLog.duplicatesSkipped++;
      continue;
    }

    process.stdout.write(`  [${i + 1}/${seenDirNames.length}] ${name}... `);

    const websiteInfo = await checkWebsite(guessDomain(name));
    const hasWebsite = websiteInfo !== null && websiteInfo.html.length > 100;

    const industry = detectIndustry(name, '');
    const html = websiteInfo ? websiteInfo.html : '';
    const businessType = detectBusinessType(name, '', html);

    let sourceCount = 0;
    for (const src of runLog.sources) {
      if (src.found > 0) sourceCount++;
    }
    const sourceWeight = sourceCount > 0 ? Math.min(sourceCount / SOURCES.length, 1) : 0.5;
    const emailFree = html ? /(gmail\.com|yahoo\.com|outlook\.com|aol\.com|sbcglobal\.net)/i.test(html) : false;
    const score = estimateScore(hasWebsite, businessType, industry, emailFree, sourceWeight);

    if (businessType !== 'Local Service') {
      console.log(`⏭ ${businessType}`);
      continue;
    }

    // Skip excluded industries (e.g., Manufacturing, Medical, Legal)
    if (EXCLUDED_INDUSTRIES.includes(industry)) {
      console.log(`⏭ Excluded industry: ${industry}`);
      continue;
    }

    const lead = {
      id: 'lead_' + Date.now().toString(36) + Math.random().toString(36).substring(2, 6),
      businessName: name,
      industry,
      category: industry,
      city,
      address: `Serving ${city}, OH`,
      phone: '',
      website: websiteInfo ? websiteInfo.url : null,
      email: '',
      emailType: emailFree ? 'Free Email' : hasWebsite ? 'Domain Email' : '',
      websiteQuality: !hasWebsite ? 'None' : (html && html.length < 300 ? 'Basic/Outdated' : html.includes('wp-content') || html.includes('wordpress') ? 'Average' : 'Basic/Outdated'),
      score,
      tier: score >= 8 ? 1 : 2,
      businessType,
      gbpUrl: '',
      platform: 'google',
      status: 'new',
      contactDate: '',
      discoveredAt: new Date().toISOString(),
      lastChecked: new Date().toISOString(),
      notes: `Discovered via web directory scrape. ${hasWebsite ? 'Has site (Basic/Outdated)' : 'No website found'}. ${COUNTY.displayName}`,
      source: 'web-discovery',
    };

    newLeads.push(lead);
    console.log(`✅ Added (${businessType}, ${industry}, Score ${score})`);
  }

  // ── Phase 4: Merge and save ──
  const allLeads = [...leads, ...newLeads];
  writeJSON(LEADS_FILE, allLeads);

  // ── Phase 5: Stats ──
  runLog.newLeadsCount = newLeads.length;
  runLog.totalLeads = allLeads.length;
  runLog.durationMs = Date.now() - startTime;
  stats.runs.push(runLog);
  saveStats(stats);

  const t1 = allLeads.filter(l => l.tier === 1).length;
  const t2 = allLeads.filter(l => l.tier === 2).length;
  const ls = allLeads.filter(l => l.businessType === 'Local Service').length;

  const industryCounts = {};
  for (const l of allLeads) {
    industryCounts[l.industry] = (industryCounts[l.industry] || 0) + 1;
  }
  const sortedIndustries = Object.entries(industryCounts).sort((a, b) => b[1] - a[1]);

  console.log(`\n  ─────────────────────────────────────`);
  console.log(`  ✅ Discovery complete (${(runLog.durationMs / 1000).toFixed(1)}s)`);
  console.log(`  County: ${COUNTY.displayName}`);
  console.log(`  New leads added: ${newLeads.length}`);
  console.log(`  Total in DB: ${allLeads.length}`);
  console.log(`  Local Service: ${ls}`);
  console.log(`  Tier 1: ${t1}`);
  console.log(`  Tier 2: ${t2}`);
  console.log(`  Duplicates skipped: ${runLog.duplicatesSkipped}`);
  console.log(`\n  Source breakdown:`);
  for (const s of runLog.sources) {
    console.log(`    ${s.name}: ${s.found} candidates`);
  }
  console.log(`\n  File: ${LEADS_FILE}\n`);

  writeDailyReport(runLog, newLeads.length, allLeads.length, t1, t2, sortedIndustries);
}

function writeDailyReport(runLog, newCount, total, t1, t2, industries) {
  const reportPath = path.join(STATS_DIR, 'leads-discovery.md');
  const date = new Date().toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });
  const time = new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', timeZoneName: 'short' });

  let md = `# Lead Discovery — Daily Report\n\n`;
  md += `**Date:** ${date}\n`;
  md += `**Run Time:** ${time}\n`;
  md += `**Duration:** ${(runLog.durationMs / 1000).toFixed(1)}s\n`;
  md += `**Location:** ${COUNTY.displayName}\n\n`;
  md += `## Results\n\n`;
  md += `| Metric | Value |\n`;
  md += `|--------|-------|\n`;
  md += `| New leads found | **${newCount}** |\n`;
  md += `| Total leads in DB | **${total}** |\n`;
  md += `| Tier 1 (high priority) | **${t1}** |\n`;
  md += `| Tier 2 | **${t2}** |\n`;
  md += `| Duplicates skipped | **${runLog.duplicatesSkipped}** |\n\n`;

  md += `## Sources\n\n`;
  md += `| Source | Candidates |\n`;
  md += `|--------|-----------:|\n`;
  for (const s of runLog.sources) {
    md += `| ${s.name} | ${s.found} |\n`;
  }

  if (newCount === 0) {
    md += `\n## Notes\n\n`;
    md += `- No new leads found this run.\n`;
    if (runLog.sources.every(s => s.found === 0)) {
      md += `- All sources returned zero candidates — directories may have changed format or may be blocking requests.\n`;
      md += `- Seed fallback businesses were checked but all were already in the database.\n`;
    }
  }

  md += `\n## Industry Breakdown\n\n`;
  md += `| Industry | Count |\n`;
  md += `|----------|------:|\n`;
  for (const [ind, count] of industries) {
    md += `| ${ind} | ${count} |\n`;
  }

  md += `\n---\n\n`;
  md += `*Generated by Beaker 🧪*\n`;

  fs.writeFileSync(reportPath, md, 'utf-8');
}

function guessDomain(name) {
  const domain = name.toLowerCase()
    .replace(/['&,.]/g, '')
    .replace(/\s+/g, '')
    .replace(/[^a-z0-9]/g, '');
  if (domain.length < 5) return name.replace(/\s+/g, '');
  return `${domain}.com`;
}

function guessCity(name) {
  const lower = name.toLowerCase();
  for (const c of COUNTY.cities) {
    if (lower.includes(c)) return c.charAt(0).toUpperCase() + c.slice(1);
  }
  return '';
}

discover().catch(e => console.error('  ❌', e.message));