/**
 * Import leads from CSV spreadsheet
 * 
 * Reads from the downloaded CSV, deduplicates by Company+City+Address,
 * maps columns to our model, and updates leads.json.
 * 
 * Usage: node scripts/import-leads-csv.js <csv-path>
 *   Defaults to %TEMP%\leads-import.csv if no path given
 */

const fs = require('fs');
const path = require('path');

const DATA_DIR = path.join(__dirname, '..', 'data');
const LEADS_FILE = path.join(DATA_DIR, 'leads.json');

// Score → Tier mapping
function scoreToTier(score, websiteQuality) {
  const s = parseInt(score) || 0;
  if (s >= 8) return 1;
  if (s >= 5) return 2;
  return 3;
}

function scoreToIndustry(businessName, notes, city) {
  const keywords = [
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
    { kw: ['auto', 'auto repair', 'mechanic', 'tire', 'garage', 'automotive'], industry: 'Automotive' },
    { kw: ['pest', 'exterm'], industry: 'Pest Control' },
    { kw: ['masonry', 'mason', 'brick', 'stone'], industry: 'Masonry' },
    { kw: ['floor', 'tile', 'carpet'], industry: 'Flooring' },
    { kw: ['glass', 'window', 'mirror'], industry: 'Glass & Windows' },
    { kw: ['trash', 'dumpster', 'junk removal'], industry: 'Junk Removal' },
    { kw: ['inspect'], industry: 'Home Inspection' },
    { kw: ['bail bond'], industry: 'Bail Bonds' },
  ];

  const combined = `${businessName} ${notes || ''}`.toLowerCase();
  for (const { kw, industry } of keywords) {
    if (kw.some(k => combined.includes(k))) return industry;
  }
  return 'Home Services';
}

// Normalize name for dedup
function normalizeName(name) {
  return name
    .toLowerCase()
    .replace(/['&,.]/g, '')
    .replace(/\s+/g, ' ')
    .replace(/\b(the|llc|inc|co|const|svcs)\b/g, '')
    .replace(/[^a-z0-9 ]/g, '')
    .trim();
}

// Normalize phone for dedup
function normalizePhone(phone) {
  if (!phone || phone === '-') return '';
  return phone.replace(/[^0-9]/g, '');
}

// Normalize address for dedup
function normalizeAddress(addr) {
  if (!addr || addr === '-') return '';
  return addr
    .toLowerCase()
    .replace(/serving\s+/g, '')
    .replace(/area/g, '')
    .replace(/[^a-z0-9 ]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}

function parseCSV(text) {
  const lines = [];
  let current = '';
  let inQuotes = false;

  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    const next = text[i + 1];

    if (inQuotes) {
      if (ch === '"') {
        if (next === '"') {
          current += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        current += ch;
      }
    } else {
      if (ch === '"') {
        inQuotes = true;
      } else if (ch === ',') {
        lines.push(current);
        current = '';
      } else if (ch === '\n' || (ch === '\r' && next === '\n')) {
        lines.push(current);
        current = '';
        if (ch === '\r') i++;
        lines.push(null);
      } else if (ch === '\r') {
        lines.push(current);
        current = '';
        lines.push(null);
      } else {
        current += ch;
      }
    }
  }
  if (current) lines.push(current);

  const rows = [];
  let row = [];
  for (const cell of lines) {
    if (cell === null) {
      if (row.length > 0) rows.push(row);
      row = [];
    } else {
      row.push(cell.trim());
    }
  }
  if (row.length > 0) rows.push(row);
  return rows;
}

function readJSON(fp) {
  if (!fs.existsSync(fp)) return [];
  try { return JSON.parse(fs.readFileSync(fp, 'utf-8')); } catch { return []; }
}

function writeJSON(fp, data) {
  fs.writeFileSync(fp, JSON.stringify(data, null, 2), 'utf-8');
}

function main() {
  const csvPath = process.argv[2] || path.join(process.env.TEMP || __dirname, 'leads-import.csv');

  if (!fs.existsSync(csvPath)) {
    console.error(`  ❌ CSV not found at: ${csvPath}`);
    console.error('     Download it first or pass the path as argument.');
    process.exit(1);
  }

  console.log('\n  📥 Importing leads from CSV');
  console.log(`     ${csvPath}\n`);

  const csvText = fs.readFileSync(csvPath, 'utf-8');
  const rows = parseCSV(csvText);

  const header = rows[0];
  const colMap = {};
  header.forEach((h, i) => {
    const key = h.trim().toLowerCase().replace(/\s+/g, '');
    colMap[key] = i;
  });

  console.log(`  Columns: ${Object.keys(colMap).join(', ')}`);

  const dateCol = colMap['contactdate'];
  const nameCol = colMap['company'];
  const cityCol = colMap['city'];
  const addrCol = colMap['address'];
  const phoneCol = colMap['phone'];
  const webCol = colMap['website'];
  const emailCol = colMap['email'];
  const emailTypeCol = colMap['emailtype'];
  const wqCol = colMap['websitequality'];
  const scoreCol = colMap['score'];
  const notesCol = colMap['notes'];

  const raw = [];
  let skippedScore = 0;

  for (let r = 1; r < rows.length; r++) {
    const cols = rows[r];
    const score = parseInt(cols[scoreCol]) || 0;
    if (score < 5) {
      skippedScore++;
      continue;
    }

    raw.push({
      contactDate: cols[dateCol] || '',
      businessName: cols[nameCol] || '',
      city: cols[cityCol] || '',
      address: cols[addrCol] || '',
      phone: cols[phoneCol] || '',
      website: cols[webCol] || '',
      email: cols[emailCol] || '',
      emailType: cols[emailTypeCol] || '',
      websiteQuality: cols[wqCol] || '',
      score: parseInt(score),
      notes: cols[notesCol] || '',
    });
  }

  console.log(`  Read ${rows.length - 1} data rows`);
  console.log(`  After score>=5 filter: ${raw.length}`);
  console.log(`  Skipped (score<5): ${skippedScore}`);

  // Deduplicate by normalized name + city + address + phone
  const deduped = [];
  const seen = new Set();
  let skippedDup = 0;

  for (const lead of raw) {
    const normName = normalizeName(lead.businessName);
    const normCity = lead.city.toLowerCase().trim();
    const normAddr = normalizeAddress(lead.address);
    const normPhone = normalizePhone(lead.phone);
    const key = `${normName}||${normCity}||${normAddr}||${normPhone}`;

    if (seen.has(key)) {
      skippedDup++;
      continue;
    }
    seen.add(key);

    const tier = scoreToTier(lead.score, lead.websiteQuality);
    const industry = scoreToIndustry(lead.businessName, lead.notes, lead.city);

    const mapped = {
      id: 'lead_' + Date.now().toString(36) + Math.random().toString(36).substring(2, 6),
      businessName: lead.businessName,
      industry,
      category: industry,
      city: lead.city,
      address: lead.address || `Serving ${lead.city}, OH`,
      phone: lead.phone,
      website: lead.website || null,
      email: lead.email && lead.email.startsWith('[') ? '' : lead.email,
      emailType: lead.emailType || '',
      websiteQuality: lead.websiteQuality || '',
      score: lead.score,
      tier,
      gbpUrl: '',
      platform: 'google',
      status: 'new',
      contactDate: lead.contactDate || '',
      discoveredAt: new Date().toISOString(),
      lastChecked: new Date().toISOString(),
      notes: lead.notes,
      source: 'spreadsheet-import',
    };

    deduped.push(mapped);
  }

  console.log(`  After dedup: ${deduped.length}`);
  console.log(`  Duplicates removed: ${skippedDup}`);

  // Load existing leads and merge
  const existing = readJSON(LEADS_FILE);
  console.log(`  Existing leads in DB: ${existing.length}`);

  // Remove old spreadsheet imports for clean re-import
  const cleanExisting = existing.filter(l => l.source !== 'spreadsheet-import');

  // Merge: new deduped replaces any that match by name+city+address
  const mergedByName = new Map();
  for (const l of cleanExisting) {
    const key = `${normalizeName(l.businessName)}||${(l.city || '').toLowerCase().trim()}||${normalizeAddress(l.address || '')}`;
    mergedByName.set(key, l);
  }

  for (const l of deduped) {
    const key = `${normalizeName(l.businessName)}||${l.city.toLowerCase().trim()}||${normalizeAddress(l.address || '')}`;
    mergedByName.set(key, l);
  }

  const final = [...mergedByName.values()];

  // Sort by score desc, tier asc
  final.sort((a, b) => {
    if ((b.score || 0) !== (a.score || 0)) return (b.score || 0) - (a.score || 0);
    return a.tier - b.tier;
  });

  writeJSON(LEADS_FILE, final);

  const tier1 = final.filter(l => l.tier === 1).length;
  const tier2 = final.filter(l => l.tier === 2).length;
  const gcities = ['chardon','middlefield','chesterland','newbury','burton','novelty','hambden','montville','parkman','thompson','troy','munson','huntsburg'];
  const geauga = final.filter(l => gcities.some(c => (l.city || '').toLowerCase().includes(c))).length;
  const freeEmail = final.filter(l => l.emailType === 'Free Email').length;

  const topByCat = {};
  for (const l of final) {
    const ind = l.industry || 'Other';
    topByCat[ind] = (topByCat[ind] || 0) + 1;
  }

  console.log(`\n  ─────────────────────────────────────`);
  console.log(`  ✅ Import complete`);
  console.log(`     Total leads in DB: ${final.length}`);
  console.log(`     Tier 1 (high priority): ${tier1}`);
  console.log(`     Tier 2 (medium priority): ${tier2}`);
  console.log(`     Geauga County leads: ${geauga}`);
  console.log(`     Free email users: ${freeEmail}`);
  console.log(`\n  By industry:`);
  Object.entries(topByCat)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 10)
    .forEach(([ind, cnt]) => console.log(`     ${ind}: ${cnt}`));

  console.log(`\n  File: ${LEADS_FILE}`);
}

main();