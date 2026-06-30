/**
 * Lead Discovery Script — Golden Path SEO
 * 
 * Uses Google Places API to find businesses in Geauga County, OH.
 * Identifies leads by tier:
 *   Tier 1: Has GBP but NO website
 *   Tier 2: Has GBP, website is a 3rd-party platform (Facebook, Angi, etc.)
 * 
 * Usage: node scripts/discover-leads.js [--api-key KEY]
 * 
 * Requires: GOOGLE_API_KEY env variable or --api-key arg
 */

const https = require('https');
const fs = require('fs');
const path = require('path');

const DATA_DIR = path.join(__dirname, '..', 'data');
const LEADS_FILE = path.join(DATA_DIR, 'leads.json');

// Geauga County, OH — bounding box
const GEAUGA_BOUNDS = {
  north: 41.65,
  south: 41.35,
  east: -81.0,
  west: -81.4
};

// Business categories to search (Places API types)
const CATEGORIES = [
  'restaurant', 'bakery', 'cafe',
  'plumber', 'electrician', 'hvac_contractor', 'roofing_contractor',
  'dentist', 'doctor', 'physiotherapist', 'veterinary_care',
  'auto_repair', 'car_dealer', 'gas_station',
  'hair_salon', 'beauty_salon', 'barber', 'spa',
  'gym', 'fitness_center',
  'lawyer', 'real_estate_agency', 'insurance_agency',
  'store', 'shopping_mall', 'supermarket',
  'landscaper', 'painter', 'moving_company', 'cleaning_service',
  'hotel', 'lodging',
  'church', 'place_of_worship',
  'bank', 'accounting', 'taxi_stand',
  'pet_store', 'grocery_store', 'hardware_store',
  'laundry', 'dry_cleaner', 'locksmith',
  'photographer', 'travel_agency'
];

// Third-party platforms that aren't real websites
const PLATFORM_DOMAINS = [
  'facebook.com', 'fb.com',
  'angi.com', 'angieslist.com',
  'yelp.com',
  'yellowpages.com',
  'manta.com',
  'bbb.org',
  'nextdoor.com',
  'thumbtack.com',
  'homeadvisor.com',
  'merchantcircle.com',
  'citysearch.com',
  'superpages.com',
  'hotfrog.com',
  'kudzu.com',
  'cylex.us.com',
  'foursquare.com',
  'instagram.com',
  'tripadvisor.com'
];

// --- Helpers ---

function readJSON(filePath) {
  if (!fs.existsSync(filePath)) {
    fs.writeFileSync(filePath, '[]', 'utf-8');
    return [];
  }
  try {
    return JSON.parse(fs.readFileSync(filePath, 'utf-8'));
  } catch {
    return [];
  }
}

function writeJSON(filePath, data) {
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf-8');
}

function isPlatformSite(website) {
  if (!website) return false;
  const url = website.toLowerCase();
  return PLATFORM_DOMAINS.some(d => url.includes(d));
}

function classifyTier(hasWebsite) {
  if (!hasWebsite) return 1;
  if (isPlatformSite(hasWebsite)) return 2;
  return null; // Has a real website — not a lead
}

function isDuplicate(leads, name, address) {
  return leads.some(l =>
    l.businessName.toLowerCase() === name.toLowerCase() &&
    l.address && address &&
    l.address.toLowerCase() === address.toLowerCase()
  );
}

// --- Google Places API ---

function placesNearbySearch(apiKey, location, radius, type) {
  return new Promise((resolve, reject) => {
    const url = `https://maps.googleapis.com/maps/api/place/nearbysearch/json?location=${location}&radius=${radius}&type=${type}&key=${apiKey}`;
    
    https.get(url, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          resolve(parsed.results || []);
        } catch (e) {
          reject(e);
        }
      });
    }).on('error', reject);
  });
}

function placeDetails(apiKey, placeId) {
  return new Promise((resolve, reject) => {
    const fields = 'website,formatted_phone_number,url,name,formatted_address,types';
    const url = `https://maps.googleapis.com/maps/api/place/details/json?place_id=${placeId}&fields=${fields}&key=${apiKey}`;
    
    https.get(url, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          resolve(parsed.result || null);
        } catch (e) {
          reject(e);
        }
      });
    }).on('error', reject);
  });
}

// --- Main ---

async function discover(apiKey) {
  console.log('\n  📡 Golden Path Lead Discovery');
  console.log('  ─────────────────────────────\n');
  console.log(`  Location: Geauga County, OH`);
  console.log(`  Categories: ${CATEGORIES.length} business types\n`);

  const leads = readJSON(LEADS_FILE);
  let newLeads = [];
  let totalSkipped = 0;
  let totalFound = 0;
  let totalErrors = 0;

  // Grid scan Geauga County
  const step = 0.05; // ~3.5 miles per step
  const radius = 3000; // 3km radius per search

  const points = [];
  for (let lat = GEAUGA_BOUNDS.south; lat <= GEAUGA_BOUNDS.north; lat += step) {
    for (let lng = GEAUGA_BOUNDS.west; lng <= GEAUGA_BOUNDS.east; lng += step) {
      points.push(`${lat},${lng}`);
    }
  }

  console.log(`  Grid points: ${points.length}`);
  console.log(`  Starting scan...\n`);

  const seen = new Set();

  for (let pi = 0; pi < points.length; pi++) {
    const point = points[pi];

    for (const category of CATEGORIES) {
      try {
        const results = await placesNearbySearch(apiKey, point, radius, category);
        
        for (const place of results) {
          if (seen.has(place.place_id)) continue;
          seen.add(place.place_id);
          
          // Get details with website info
          const details = await placeDetails(apiKey, place.place_id);
          if (!details) continue;

          const website = details.website || null;
          const tier = classifyTier(website);
          
          if (tier === null) {
            totalSkipped++;
            continue; // Has real website — skip
          }

          const name = details.name || place.name || 'Unknown';
          const address = details.formatted_address || place.vicinity || '';
          const phone = details.formatted_phone_number || '';
          const gbpUrl = details.url || '';

          if (isDuplicate(leads, name, address)) {
            totalSkipped++;
            continue;
          }
          if (isDuplicate(newLeads, name, address)) {
            totalSkipped++;
            continue;
          }

          const platform = isPlatformSite(website) ? getPlatformName(website) : 'google';
          const lead = {
            id: 'lead_' + Date.now().toString(36) + Math.random().toString(36).substr(2, 4),
            businessName: name,
            category: category.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()),
            address,
            phone,
            tier,
            gbpUrl,
            website,
            platform,
            status: 'new',
            discoveredAt: new Date().toISOString(),
            lastChecked: new Date().toISOString(),
            notes: ''
          };

          newLeads.push(lead);
          totalFound++;
          
          const tierLabel = tier === 1 ? 'TIER 1 ★' : 'tier 2';
          console.log(`  [${tierLabel}] ${name} — ${address ? address.split(',')[0] : 'no address'}`);
        }

        // Small delay to avoid rate limiting
        await delay(100);
      } catch (err) {
        totalErrors++;
        if (totalErrors > 10) {
          console.log(`\n  ⚠ Too many errors. Google API key may need billing enabled.`);
          break;
        }
      }
    }
    
    // Progress indicator every few grid points
    if (pi > 0 && pi % 3 === 0) {
      console.log(`  Progress: ${pi}/${points.length} grid points scanned...`);
    }
  }

  // Save results
  const allLeads = [...leads, ...newLeads];
  writeJSON(LEADS_FILE, allLeads);

  console.log(`\n  ─────────────────────────────`);
  console.log(`  ✅ Scan complete`);
  console.log(`  New leads found: ${newLeads.length}`);
  console.log(`  Tier 1 (no website): ${newLeads.filter(l => l.tier === 1).length}`);
  console.log(`  Tier 2 (platform only): ${newLeads.filter(l => l.tier === 2).length}`);
  console.log(`  Total in database: ${allLeads.length}`);
  console.log(`  Skipped (has website/duplicate): ${totalSkipped}`);
  console.log(`  Errors: ${totalErrors}\n`);
}

function getPlatformName(url) {
  const u = url.toLowerCase();
  if (u.includes('facebook') || u.includes('fb.com')) return 'facebook';
  if (u.includes('angi')) return 'angi';
  if (u.includes('yelp')) return 'yelp';
  if (u.includes('instagram')) return 'instagram';
  if (u.includes('tripadvisor')) return 'tripadvisor';
  return 'other';
}

function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}

// --- CLI ---
const apiKey = process.argv.find(a => a.startsWith('--api-key='))?.split('=')[1] || process.env.GOOGLE_API_KEY;

if (!apiKey) {
  console.log('\n  ⚠ No Google API key found.');
  console.log('  Set GOOGLE_API_KEY environment variable or pass --api-key=YOUR_KEY\n');
  
  // Seed some sample leads for demo/testing
  console.log('  Seeding sample leads for demo...\n');
  seedSampleLeads();
  process.exit(0);
}

discover(apiKey).catch(err => {
  console.error('  ❌ Error:', err.message);
  process.exit(1);
});

function seedSampleLeads() {
  const leads = readJSON(LEADS_FILE);
  const samples = [
    { name: "Chardon Family Diner", category: "Restaurant", address: "100 Main St, Chardon, OH 44024", tier: 1 },
    { name: "Geauga Auto Works", category: "Auto Repair", address: "555 South St, Chardon, OH 44024", tier: 1 },
    { name: "Newbury Hardware & Supply", category: "Hardware Store", address: "8000 Auburn Rd, Newbury, OH 44065", tier: 1 },
    { name: "Chesterland Pet Grooming", category: "Pet Store", address: "12500 Chillicothe Rd, Chesterland, OH 44026", tier: 1 },
    { name: "Bainbridge Dental Care", category: "Dentist", address: "17840 Chillicothe Rd, Bainbridge, OH 44023", tier: 2 },
    { name: "Middlefield Bakery", category: "Bakery", address: "15000 W High St, Middlefield, OH 44062", tier: 1 },
    { name: "Burton Farm Supply", category: "Store", address: "14500 E Park St, Burton, OH 44021", tier: 1 },
    { name: "Aqua Blue Cleaning Service", category: "Cleaning Service", address: "PO Box 234, Novelty, OH 44072", tier: 2 },
    { name: "South Russell Electric", category: "Electrician", address: "5200 Chillicothe Rd, South Russell, OH 44022", tier: 1 },
    { name: "Thompson Lawn Pros", category: "Landscaper", address: "PO Box 512, Thompson, OH 44086", tier: 2 }
  ];

  let added = 0;
  for (const s of samples) {
    if (!isDuplicate(leads, s.name, s.address)) {
      leads.push({
        id: 'lead_' + Date.now().toString(36) + Math.random().toString(36).substr(2, 4),
        businessName: s.name,
        category: s.category,
        address: s.address,
        phone: '',
        tier: s.tier,
        gbpUrl: '',
        website: null,
        platform: 'google',
        status: 'new',
        discoveredAt: new Date().toISOString(),
        lastChecked: new Date().toISOString(),
        notes: ''
      });
      added++;
    }
  }

  writeJSON(LEADS_FILE, leads);
  console.log(`  Seeded ${added} sample leads for Geauga County.`);
  console.log(`  Total leads in database: ${leads.length}\n`);
  console.log('  To run live discovery, set GOOGLE_API_KEY env var.');
  console.log('  Get a key at: https://console.cloud.google.com/apis/credentials\n');
}