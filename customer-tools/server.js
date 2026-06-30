const express = require('express');
const fs = require('fs');
const path = require('path');
const cors = require('cors');

const app = express();
const PORT = 3456;

// --- Middleware ---
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, 'public')));

// --- Data helpers ---
const DATA_DIR = path.join(__dirname, 'data');
const CUSTOMERS_FILE = path.join(DATA_DIR, 'customers.json');
const TOOLS_FILE = path.join(DATA_DIR, 'tools.json');
const TASKS_FILE = path.join(DATA_DIR, 'tasks.json');

function readJSON(filePath) {
  if (!fs.existsSync(filePath)) {
    fs.writeFileSync(filePath, '[]', 'utf-8');
    return [];
  }
  const raw = fs.readFileSync(filePath, 'utf-8');
  return JSON.parse(raw);
}

function writeJSON(filePath, data) {
  fs.writeFileSync(filePath, JSON.stringify(data, null, 2), 'utf-8');
}

function generateId(prefix) {
  const n = Date.now().toString(36).toUpperCase() + Math.random().toString(36).substring(2, 5).toUpperCase();
  return `${prefix}_${n}`;
}

// --- API Routes ---

// Customers
app.get('/api/customers', (req, res) => {
  const customers = readJSON(CUSTOMERS_FILE);
  res.json(customers);
});

app.get('/api/customers/:id', (req, res) => {
  const customers = readJSON(CUSTOMERS_FILE);
  const customer = customers.find(c => c.id === req.params.id);
  if (!customer) return res.status(404).json({ error: 'Customer not found' });
  res.json(customer);
});

app.post('/api/customers', (req, res) => {
  const { name, industry, location, website, contactName, contactEmail, contactPhone } = req.body;
  if (!name) return res.status(400).json({ error: 'Name is required' });

  const customers = readJSON(CUSTOMERS_FILE);
  const newCustomer = {
    id: generateId('cust'),
    name,
    industry: industry || '',
    location: location || '',
    website: website || '',
    contactName: contactName || '',
    contactEmail: contactEmail || '',
    contactPhone: contactPhone || '',
    status: 'active',
    createdAt: new Date().toISOString(),
    toolCount: 0
  };
  customers.push(newCustomer);
  writeJSON(CUSTOMERS_FILE, customers);
  res.status(201).json(newCustomer);
});

app.patch('/api/customers/:id', (req, res) => {
  const customers = readJSON(CUSTOMERS_FILE);
  const idx = customers.findIndex(c => c.id === req.params.id);
  if (idx === -1) return res.status(404).json({ error: 'Customer not found' });

  customers[idx] = { ...customers[idx], ...req.body, id: customers[idx].id };
  writeJSON(CUSTOMERS_FILE, customers);
  res.json(customers[idx]);
});

app.delete('/api/customers/:id', (req, res) => {
  let customers = readJSON(CUSTOMERS_FILE);
  customers = customers.filter(c => c.id !== req.params.id);
  writeJSON(CUSTOMERS_FILE, customers);
  res.json({ success: true });
});

// Tools
app.get('/api/tools', (req, res) => {
  const tools = readJSON(TOOLS_FILE);
  const { customerId, status } = req.query;
  let filtered = tools;
  if (customerId) filtered = filtered.filter(t => t.customerId === customerId);
  if (status) filtered = filtered.filter(t => t.status === status);
  res.json(filtered);
});

app.get('/api/tools/:id', (req, res) => {
  const tools = readJSON(TOOLS_FILE);
  const tool = tools.find(t => t.id === req.params.id);
  if (!tool) return res.status(404).json({ error: 'Tool not found' });
  res.json(tool);
});

app.post('/api/tools', (req, res) => {
  const { name, description, type, customerId, config } = req.body;
  if (!name || !type || !customerId) return res.status(400).json({ error: 'Name, type, and customerId are required' });

  const tools = readJSON(TOOLS_FILE);
  const newTool = {
    id: generateId('tool'),
    name,
    description: description || '',
    type,
    customerId,
    status: 'draft',
    config: config || {},
    createdAt: new Date().toISOString(),
    lastRun: null
  };
  tools.push(newTool);
  writeJSON(TOOLS_FILE, tools);

  // Update customer tool count
  const customers = readJSON(CUSTOMERS_FILE);
  const custIdx = customers.findIndex(c => c.id === customerId);
  if (custIdx !== -1) {
    customers[custIdx].toolCount = tools.filter(t => t.customerId === customerId).length;
    writeJSON(CUSTOMERS_FILE, customers);
  }

  res.status(201).json(newTool);
});

app.patch('/api/tools/:id', (req, res) => {
  const tools = readJSON(TOOLS_FILE);
  const idx = tools.findIndex(t => t.id === req.params.id);
  if (idx === -1) return res.status(404).json({ error: 'Tool not found' });

  tools[idx] = { ...tools[idx], ...req.body, id: tools[idx].id };
  writeJSON(TOOLS_FILE, tools);
  res.json(tools[idx]);
});

app.delete('/api/tools/:id', (req, res) => {
  let tools = readJSON(TOOLS_FILE);
  const deletedTool = tools.find(t => t.id === req.params.id);
  tools = tools.filter(t => t.id !== req.params.id);
  writeJSON(TOOLS_FILE, tools);

  // Update customer tool count
  if (deletedTool) {
    const customers = readJSON(CUSTOMERS_FILE);
    const custIdx = customers.findIndex(c => c.id === deletedTool.customerId);
    if (custIdx !== -1) {
      customers[custIdx].toolCount = tools.filter(t => t.customerId === deletedTool.customerId).length;
      writeJSON(CUSTOMERS_FILE, customers);
    }
  }

  res.json({ success: true });
});

// --- Leads ---
const LEADS_FILE = path.join(DATA_DIR, 'leads.json');

app.get('/api/leads', (req, res) => {
  const leads = readJSON(LEADS_FILE);
  const { tier, status, search, businessType, industry, minScore } = req.query;
  let filtered = leads;
  if (tier) filtered = filtered.filter(l => l.tier === parseInt(tier));
  if (status) filtered = filtered.filter(l => l.status === status);
  if (businessType) filtered = filtered.filter(l => l.businessType === businessType);
  if (industry) filtered = filtered.filter(l => (l.industry || '').toLowerCase() === industry.toLowerCase());
  if (minScore) filtered = filtered.filter(l => (l.score || 0) >= parseInt(minScore));
  if (search) {
    const q = search.toLowerCase();
    filtered = filtered.filter(l =>
      l.businessName.toLowerCase().includes(q) ||
      (l.address || '').toLowerCase().includes(q) ||
      (l.city || '').toLowerCase().includes(q) ||
      (l.category || '').toLowerCase().includes(q)
    );
  }
  res.json(filtered);
});

app.post('/api/leads', (req, res) => {
  const { businessName, category, address, phone, tier, gbpUrl, website, platform } = req.body;
  if (!businessName) return res.status(400).json({ error: 'Business name is required' });

  const leads = readJSON(LEADS_FILE);
  // Dedup by business name + address
  const exists = leads.some(l =>
    l.businessName.toLowerCase() === businessName.toLowerCase() &&
    l.address && req.body.address &&
    l.address.toLowerCase() === req.body.address.toLowerCase()
  );
  if (exists) return res.status(409).json({ error: 'Lead already exists' });

  const newLead = {
    id: generateId('lead'),
    businessName,
    category: category || 'Unknown',
    address: address || '',
    phone: phone || '',
    tier: tier || 2,
    gbpUrl: gbpUrl || '',
    website: website || null,
    platform: platform || 'google',
    status: 'new',
    discoveredAt: new Date().toISOString(),
    lastChecked: new Date().toISOString(),
    notes: ''
  };
  leads.push(newLead);
  writeJSON(LEADS_FILE, leads);
  res.status(201).json(newLead);
});

app.patch('/api/leads/:id', (req, res) => {
  const leads = readJSON(LEADS_FILE);
  const idx = leads.findIndex(l => l.id === req.params.id);
  if (idx === -1) return res.status(404).json({ error: 'Lead not found' });
  leads[idx] = { ...leads[idx], ...req.body, id: leads[idx].id, lastChecked: new Date().toISOString() };
  writeJSON(LEADS_FILE, leads);
  res.json(leads[idx]);
});

app.delete('/api/leads/:id', (req, res) => {
  let leads = readJSON(LEADS_FILE);
  leads = leads.filter(l => l.id !== req.params.id);
  writeJSON(LEADS_FILE, leads);
  res.json({ success: true });
});

app.get('/api/leads/stats', (req, res) => {
  const leads = readJSON(LEADS_FILE);
  const byType = {};
  leads.forEach(l => {
    const t = l.businessType || 'Unclassified';
    byType[t] = (byType[t] || 0) + 1;
  });
  const industries = {};
  leads.forEach(l => {
    const ind = l.industry || 'Other';
    industries[ind] = (industries[ind] || 0) + 1;
  });
  res.json({
    total: leads.length,
    tier1: leads.filter(l => l.tier === 1).length,
    tier2: leads.filter(l => l.tier === 2).length,
    byType,
    industries: Object.keys(industries).sort(),
    byStatus: {
      new: leads.filter(l => l.status === 'new').length,
      contacted: leads.filter(l => l.status === 'contacted').length,
      qualified: leads.filter(l => l.status === 'qualified').length,
      rejected: leads.filter(l => l.status === 'rejected').length
    },
    today: leads.filter(l => {
      const d = new Date(l.discoveredAt);
      const now = new Date();
      return d.toDateString() === now.toDateString();
    }).length
  });
});

// Trigger discovery (runs web-based discovery script)
app.post('/api/leads/discover', (req, res) => {
  const { execSync } = require('child_process');
  const scriptPath = path.join(__dirname, 'scripts', 'web-discover.js');
  try {
    execSync(`node "${scriptPath}"`, { timeout: 60000, cwd: __dirname });
    res.json({ success: true, message: 'Web discovery complete' });
  } catch (e) {
    res.json({ success: true, message: 'Discovery ran with warnings: ' + e.message });
  }
});

// Tool types catalog
app.get('/api/tool-types', (req, res) => {
  res.json([
    { id: 'seo-audit', name: 'SEO Audit Tool', icon: '🔍', description: 'Automated local SEO audits and recommendations' },
    { id: 'gbp-monitor', name: 'GBP Monitor', icon: '📍', description: 'Google Business Profile performance tracking' },
    { id: 'review-monitor', name: 'Review Monitor', icon: '⭐', description: 'Cross-platform review aggregation and alerts' },
    { id: 'rank-tracker', name: 'Rank Tracker', icon: '📈', description: 'Keyword ranking position monitoring' },
    { id: 'website-analyzer', name: 'Website Analyzer', icon: '🌐', description: 'On-page SEO analysis and suggestions' }
  ]);
});

// Dashboard stats
app.get('/api/dashboard', (req, res) => {
  const customers = readJSON(CUSTOMERS_FILE);
  const tools = readJSON(TOOLS_FILE);
  res.json({
    totalCustomers: customers.length,
    activeCustomers: customers.filter(c => c.status === 'active').length,
    totalTools: tools.length,
    activeTools: tools.filter(t => t.status === 'active').length,
    recentActivity: [
      { type: 'tool_run', toolId: 'tool_001', toolName: 'Local SEO Audit Tool', customerName: 'Main Street Bakery', time: '2 hours ago' },
      { type: 'tool_created', toolId: 'tool_004', toolName: 'Rank Tracker', customerName: 'Main Street Bakery', time: '3 days ago' },
      { type: 'customer_added', customerId: 'cust_003', customerName: 'Riverside Dental', time: '1 week ago' }
    ]
  });
});

// --- Tasks API ---

app.get('/api/tasks', (req, res) => {
  const tasks = readJSON(TASKS_FILE);
  res.json(tasks);
});

app.post('/api/tasks', (req, res) => {
  const tasks = readJSON(TASKS_FILE);
  const { title, description, priority, subtasks } = req.body;
  if (!title) return res.status(400).json({ error: 'Title required' });
  const task = {
    id: generateId('task'),
    title,
    description: description || '',
    status: 'backlog',
    priority: priority || 'medium',
    subtasks: subtasks || [],
    comments: [],
    createdAt: new Date().toISOString(),
    updatedAt: new Date().toISOString()
  };
  tasks.push(task);
  writeJSON(TASKS_FILE, tasks);
  res.status(201).json(task);
});

app.put('/api/tasks/:id', (req, res) => {
  const tasks = readJSON(TASKS_FILE);
  const idx = tasks.findIndex(t => t.id === req.params.id);
  if (idx === -1) return res.status(404).json({ error: 'Task not found' });
  const updated = { ...tasks[idx], ...req.body, id: tasks[idx].id, updatedAt: new Date().toISOString() };
  tasks[idx] = updated;
  writeJSON(TASKS_FILE, tasks);
  res.json(updated);
});

app.delete('/api/tasks/:id', (req, res) => {
  let tasks = readJSON(TASKS_FILE);
  tasks = tasks.filter(t => t.id !== req.params.id);
  writeJSON(TASKS_FILE, tasks);
  res.json({ ok: true });
});

// --- Serve frontend for all other routes ---
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, 'public', 'index.html'));
});

// --- Start ---
app.listen(PORT, () => {
  console.log(`\n  🧪 Golden Path Mission Control`);
  console.log(`  ─────────────────────────────`);
  console.log(`  Running on http://localhost:${PORT}`);
  console.log(`  Dashboard ready → http://localhost:${PORT}/#dashboard\n`);
});

