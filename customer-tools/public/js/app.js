/* === Golden Path Mission Control — Frontend App === */
const API = '/api';

// --- State ---
let state = {
  customers: [],
  tools: [],
  toolTypes: [],
  dashboard: null,
  currentView: 'dashboard'
};

// --- Navigation ---
function navigate(view) {
  window.location.hash = view;
}

function handleNav() {
  const view = window.location.hash.replace('#', '') || 'dashboard';
  state.currentView = view;

  document.querySelectorAll('.nav-item').forEach(el => {
    el.classList.toggle('active', el.dataset.view === view);
  });

  const titles = {
    dashboard: 'Dashboard',
    customers: 'Customers',
    tools: 'Tool Builder',
    office: 'Office',
    leads: 'Lead Finder',
    tasks: 'Tasks',
    calendar: 'Calendar',
    team: 'Team',
    settings: 'Settings'
  };
  document.getElementById('page-title').textContent = titles[view] || 'Dashboard';

  renderView(view);
}

// --- API helpers ---
async function apiFetch(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options
  });
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

async function loadData() {
  try {
    const [customers, tools, toolTypes, dashboard] = await Promise.all([
      apiFetch('/customers'),
      apiFetch('/tools'),
      apiFetch('/tool-types'),
      apiFetch('/dashboard')
    ]);
    state.customers = customers;
    state.tools = tools;
    state.toolTypes = toolTypes;
    state.dashboard = dashboard;
  } catch (e) {
    showToast('Failed to load data: ' + e.message);
  }
}

// --- Toast ---
function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.classList.remove('hidden');
  clearTimeout(el._timeout);
  el._timeout = setTimeout(() => el.classList.add('hidden'), 3000);
}

// --- Modal ---
function openModal(title, bodyHtml, footerHtml = '') {
  document.getElementById('modal-title').textContent = title;
  document.getElementById('modal-body').innerHTML = bodyHtml;
  document.getElementById('modal-footer').innerHTML = footerHtml;
  document.getElementById('modal').classList.remove('hidden');
}

function closeModal() {
  document.getElementById('modal').classList.add('hidden');
}

document.getElementById('modal-close').addEventListener('click', closeModal);
document.getElementById('modal').addEventListener('click', (e) => {
  if (e.target.classList.contains('modal-backdrop')) closeModal();
});

// === View Renderers ===

// --- Dashboard ---
function renderDashboard() {
  const d = state.dashboard;
  if (!d) return;

  const container = document.getElementById('view-container');
  container.innerHTML = `
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Total Customers</div>
        <div class="stat-value">${d.totalCustomers}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Active Customers</div>
        <div class="stat-value stat-accent">${d.activeCustomers}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Total Tools</div>
        <div class="stat-value">${d.totalTools}</div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Active Tools</div>
        <div class="stat-value stat-accent">${d.activeTools}</div>
      </div>
    </div>

    <div class="section-title">Recent Activity</div>
    <div class="activity-list">
      ${d.recentActivity.map(a => `
        <div class="activity-item">
          <div class="activity-dot"></div>
          <div class="activity-text">
            ${a.type === 'tool_run' ? `<strong>${a.toolName}</strong> ran for <strong>${a.customerName}</strong>` :
              a.type === 'tool_created' ? `<strong>${a.toolName}</strong> created for <strong>${a.customerName}</strong>` :
              `<strong>${a.customerName}</strong> added as customer`}
          </div>
          <div class="activity-time">${a.time}</div>
        </div>
      `).join('')}
    </div>
  `;

  document.getElementById('header-action').onclick = () => showNewCustomerModal();
  document.getElementById('header-action').textContent = '+ New Customer';
}

// --- Customers ---
function renderCustomers() {
  const container = document.getElementById('view-container');
  container.innerHTML = `
    <div class="data-table">
      <div class="table-header">
        <div class="table-header-left">
          <input type="text" class="table-search" id="cust-search" placeholder="Search customers..." />
        </div>
        <button class="btn btn-primary btn-sm" id="add-customer-btn">+ Add Customer</button>
      </div>
      <div id="customer-list">
        ${state.customers.length === 0 ? `
          <div class="empty-state">
            <div class="empty-state-icon">🏢</div>
            <div class="empty-state-text">No customers yet</div>
            <div class="empty-state-sub">Add your first customer to start building tools</div>
          </div>
        ` : state.customers.map(c => `
          <div class="table-row" data-id="${c.id}">
            <div class="col-name">
              <div style="font-weight:600">${escHtml(c.name)}</div>
              <div style="font-size:12px;color:var(--text-muted)">${escHtml(c.contactName)}</div>
            </div>
            <div class="col-industry">${escHtml(c.industry)}</div>
            <div class="col-location">${escHtml(c.location)}</div>
            <div class="col-status">
              <span class="status-badge ${c.status}">${c.status}</span>
            </div>
            <div class="col-count">${c.toolCount}</div>
            <div class="col-actions">
              <button class="btn-icon edit-customer" data-id="${c.id}" title="Edit">✏️</button>
              <button class="btn-icon delete-customer" data-id="${c.id}" title="Delete">🗑️</button>
            </div>
          </div>
        `).join('')}
      </div>
    </div>
  `;

  // Search
  document.getElementById('cust-search')?.addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase();
    document.querySelectorAll('#customer-list .table-row').forEach(row => {
      const name = row.querySelector('.col-name')?.textContent?.toLowerCase() || '';
      row.style.display = name.includes(q) ? '' : 'none';
    });
  });

  // Add customer
  document.getElementById('add-customer-btn').onclick = () => showNewCustomerModal();

  // Edit customer
  document.querySelectorAll('.edit-customer').forEach(el => {
    el.onclick = (e) => {
      e.stopPropagation();
      showEditCustomerModal(el.dataset.id);
    };
  });

  // Delete customer
  document.querySelectorAll('.delete-customer').forEach(el => {
    el.onclick = async (e) => {
      e.stopPropagation();
      if (!confirm('Delete this customer? This action cannot be undone.')) return;
      await apiFetch(`/customers/${el.dataset.id}`, { method: 'DELETE' });
      await loadData();
      renderView('customers');
      showToast('Customer deleted');
    };
  });

  // Click row to view
  document.querySelectorAll('.table-row').forEach(row => {
    row.onclick = () => showCustomerDetail(row.dataset.id);
  });

  document.getElementById('header-action').onclick = () => showNewCustomerModal();
  document.getElementById('header-action').textContent = '+ New Customer';
}

// --- Tools / Tool Builder ---
function renderTools() {
  const container = document.getElementById('view-container');

  const statusFilter = state.tools.length > 0 ? `
    <select class="table-search" id="tool-status-filter" style="width:auto">
      <option value="all">All Status</option>
      <option value="active">Active</option>
      <option value="draft">Draft</option>
      <option value="archived">Archived</option>
    </select>
  ` : '';

  container.innerHTML = `
    <div class="data-table">
      <div class="table-header">
        <div class="table-header-left">
          <input type="text" class="table-search" id="tool-search" placeholder="Search tools..." />
          ${statusFilter}
        </div>
        <button class="btn btn-primary btn-sm" id="add-tool-btn">+ New Tool</button>
      </div>
      <div id="tool-list">
        ${state.tools.length === 0 ? `
          <div class="empty-state">
            <div class="empty-state-icon">🔧</div>
            <div class="empty-state-text">No tools yet</div>
            <div class="empty-state-sub">Create your first tool for a customer</div>
          </div>
        ` : state.tools.map(t => {
          const customer = state.customers.find(c => c.id === t.customerId);
          return `
          <div class="table-row" data-id="${t.id}">
            <div class="col-name">
              <div style="font-weight:600">${escHtml(t.name)}</div>
              <div style="font-size:12px;color:var(--text-muted)">${escHtml(t.description)}</div>
            </div>
            <div class="col-type">
              <span class="customer-chip">${customer ? escHtml(customer.name) : 'Unknown'}</span>
            </div>
            <div class="col-industry">${t.type}</div>
            <div class="col-status">
              <span class="status-badge ${t.status}">${t.status}</span>
            </div>
            <div class="col-actions">
              <button class="btn-icon edit-tool" data-id="${t.id}" title="Edit">✏️</button>
              <button class="btn-icon delete-tool" data-id="${t.id}" title="Delete">🗑️</button>
            </div>
          </div>`;
        }).join('')}
      </div>
    </div>
  `;

  // Search
  document.getElementById('tool-search')?.addEventListener('input', (e) => {
    const q = e.target.value.toLowerCase();
    document.querySelectorAll('#tool-list .table-row').forEach(row => {
      const text = row.textContent.toLowerCase();
      row.style.display = text.includes(q) ? '' : 'none';
    });
  });

  // Status filter
  document.getElementById('tool-status-filter')?.addEventListener('change', (e) => {
    const val = e.target.value;
    document.querySelectorAll('#tool-list .table-row').forEach(row => {
      const badge = row.querySelector('.status-badge');
      if (val === 'all' || !badge) { row.style.display = ''; return; }
      row.style.display = badge.textContent === val ? '' : 'none';
    });
  });

  // Add tool
  document.getElementById('add-tool-btn').onclick = () => showNewToolModal();

  // Edit/delete tool
  document.querySelectorAll('.edit-tool').forEach(el => {
    el.onclick = (e) => { e.stopPropagation(); showEditToolModal(el.dataset.id); };
  });
  document.querySelectorAll('.delete-tool').forEach(el => {
    el.onclick = async (e) => {
      e.stopPropagation();
      if (!confirm('Delete this tool?')) return;
      await apiFetch(`/tools/${el.dataset.id}`, { method: 'DELETE' });
      await loadData();
      renderView('tools');
      showToast('Tool deleted');
    };
  });

  document.getElementById('header-action').onclick = () => showNewToolModal();
  document.getElementById('header-action').textContent = '+ New Tool';
}

// --- Settings ---
function renderSettings() {
  const container = document.getElementById('view-container');
  container.innerHTML = `
    <div class="settings-group">
      <h3>Application Info</h3>
      <p>Mission Control — internal customer tools builder for Golden Path SEO.</p>
      <div class="info-row">
        <span class="info-label">Version</span>
        <span class="info-value">1.0.0</span>
      </div>
      <div class="info-row">
        <span class="info-label">Data Storage</span>
        <span class="info-value">JSON files</span>
      </div>
      <div class="info-row">
        <span class="info-label">Port</span>
        <span class="info-value">3456</span>
      </div>
    </div>
    <div class="settings-group">
      <h3>Data Management</h3>
      <p>Customer and tool data is stored in the <code>data/</code> directory as JSON files.</p>
      <div style="display:flex;gap:8px">
        <button class="btn btn-secondary btn-sm" id="refresh-data">Refresh Data</button>
      </div>
    </div>
    <div class="settings-group">
      <h3>Customer Count</h3>
      <p>Currently managing ${state.customers.length} customers and ${state.tools.length} tools.</p>
    </div>
  `;

  document.getElementById('refresh-data')?.addEventListener('click', async () => {
    await loadData();
    showToast('Data refreshed');
  });

  document.getElementById('header-action').onclick = null;
  document.getElementById('header-action').textContent = '';
}

// === Modals ===

function showNewCustomerModal() {
  openModal('New Customer', `
    <div class="form-group">
      <label class="form-label">Business Name</label>
      <input class="form-input" id="cust-name" placeholder="e.g. Main Street Bakery" />
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Industry</label>
        <input class="form-input" id="cust-industry" placeholder="e.g. Food & Beverage" />
      </div>
      <div class="form-group">
        <label class="form-label">Location</label>
        <input class="form-input" id="cust-location" placeholder="e.g. Chagrin Falls, OH" />
      </div>
    </div>
    <div class="form-group">
      <label class="form-label">Website</label>
      <input class="form-input" id="cust-website" placeholder="e.g. mainstreetbakery.com" />
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Contact Name</label>
        <input class="form-input" id="cust-contact" placeholder="Full name" />
      </div>
      <div class="form-group">
        <label class="form-label">Contact Email</label>
        <input class="form-input" id="cust-email" type="email" placeholder="email@example.com" />
      </div>
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn btn-primary" id="save-customer">Add Customer</button>
  `);

  document.getElementById('save-customer').onclick = async () => {
    const data = {
      name: document.getElementById('cust-name').value.trim(),
      industry: document.getElementById('cust-industry').value.trim(),
      location: document.getElementById('cust-location').value.trim(),
      website: document.getElementById('cust-website').value.trim(),
      contactName: document.getElementById('cust-contact').value.trim(),
      contactEmail: document.getElementById('cust-email').value.trim()
    };
    if (!data.name) { showToast('Business name is required'); return; }
    await apiFetch('/customers', { method: 'POST', body: JSON.stringify(data) });
    await loadData();
    closeModal();
    renderView(state.currentView);
    showToast('Customer added');
  };
}

function showEditCustomerModal(id) {
  const c = state.customers.find(x => x.id === id);
  if (!c) return;
  openModal('Edit Customer', `
    <div class="form-group">
      <label class="form-label">Business Name</label>
      <input class="form-input" id="cust-name" value="${escHtml(c.name)}" />
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Industry</label>
        <input class="form-input" id="cust-industry" value="${escHtml(c.industry)}" />
      </div>
      <div class="form-group">
        <label class="form-label">Location</label>
        <input class="form-input" id="cust-location" value="${escHtml(c.location)}" />
      </div>
    </div>
    <div class="form-group">
      <label class="form-label">Status</label>
      <select class="form-select" id="cust-status">
        <option value="active" ${c.status === 'active' ? 'selected' : ''}>Active</option>
        <option value="draft" ${c.status === 'draft' ? 'selected' : ''}>Draft</option>
        <option value="inactive" ${c.status === 'inactive' ? 'selected' : ''}>Inactive</option>
      </select>
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn btn-primary" id="save-customer">Save</button>
  `);

  document.getElementById('save-customer').onclick = async () => {
    await apiFetch(`/customers/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({
        name: document.getElementById('cust-name').value.trim(),
        industry: document.getElementById('cust-industry').value.trim(),
        location: document.getElementById('cust-location').value.trim(),
        status: document.getElementById('cust-status').value
      })
    });
    await loadData();
    closeModal();
    renderView(state.currentView);
    showToast('Customer updated');
  };
}

function showCustomerDetail(id) {
  const c = state.customers.find(x => x.id === id);
  if (!c) return;
  const cTools = state.tools.filter(t => t.customerId === id);

  const statusOpts = ['active', 'draft', 'inactive'].map(s =>
    `<option value="${s}" ${c.status === s ? 'selected' : ''}>${s.charAt(0).toUpperCase() + s.slice(1)}</option>`
  ).join('');

  openModal(c.name, `
    <div class="form-group">
      <label class="form-label">Business Name</label>
      <input class="form-input" id="cust-name" value="${escHtml(c.name)}" />
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Industry</label>
        <input class="form-input" id="cust-industry" value="${escHtml(c.industry)}" />
      </div>
      <div class="form-group">
        <label class="form-label">Location</label>
        <input class="form-input" id="cust-location" value="${escHtml(c.location)}" />
      </div>
    </div>
    <div class="form-group">
      <label class="form-label">Website</label>
      <input class="form-input" id="cust-website" value="${escHtml(c.website)}" />
    </div>
    <div class="form-group">
      <label class="form-label">Status</label>
      <select class="form-select" id="cust-status">${statusOpts}</select>
    </div>
    <div style="margin-top:16px;padding-top:16px;border-top:1px solid var(--border)">
      <div class="section-title">Tools (${cTools.length})</div>
      ${cTools.length === 0 ? '<div style="color:var(--text-muted);font-size:13px">No tools configured yet</div>' :
        cTools.map(t => `
          <div style="display:flex;align-items:center;justify-content:space-between;padding:8px 0;border-bottom:1px solid var(--border);font-size:13px">
            <div>
              <div style="font-weight:500">${escHtml(t.name)}</div>
              <div style="color:var(--text-muted);font-size:12px">${t.type}</div>
            </div>
            <span class="status-badge ${t.status}">${t.status}</span>
          </div>
        `).join('')
      }
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Close</button>
    <button class="btn btn-danger" id="delete-customer-btn">Delete Customer</button>
    <button class="btn btn-primary" id="save-customer">Save</button>
  `);

  document.getElementById('save-customer').onclick = async () => {
    await apiFetch(`/customers/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({
        name: document.getElementById('cust-name').value.trim(),
        industry: document.getElementById('cust-industry').value.trim(),
        location: document.getElementById('cust-location').value.trim(),
        website: document.getElementById('cust-website').value.trim(),
        status: document.getElementById('cust-status').value
      })
    });
    await loadData();
    closeModal();
    renderView(state.currentView);
    showToast('Customer updated');
  };

  document.getElementById('delete-customer-btn').onclick = async () => {
    if (!confirm('Delete this customer and all their tools?')) return;
    for (const t of cTools) {
      await apiFetch(`/tools/${t.id}`, { method: 'DELETE' });
    }
    await apiFetch(`/customers/${id}`, { method: 'DELETE' });
    await loadData();
    closeModal();
    renderView(state.currentView);
    showToast('Customer deleted');
  };
}

function showNewToolModal() {
  if (state.customers.length === 0) {
    showToast('Add a customer first');
    return;
  }

  const customerOptions = state.customers.map(c =>
    `<option value="${c.id}">${escHtml(c.name)}</option>`
  ).join('');

  const typeOptions = state.toolTypes.map(t =>
    `<div class="tool-type-option" data-type="${t.id}" onclick="selectToolType(this)">
      <div class="type-icon">${t.icon}</div>
      <div class="type-name">${t.name}</div>
      <div class="type-desc">${t.description}</div>
    </div>`
  ).join('');

  openModal('New Tool', `
    <div class="form-group">
      <label class="form-label">Customer</label>
      <select class="form-select" id="tool-customer">${customerOptions}</select>
    </div>
    <div class="form-group">
      <label class="form-label">Tool Name</label>
      <input class="form-input" id="tool-name" placeholder="e.g. SEO Audit Tool" />
    </div>
    <div class="form-group">
      <label class="form-label">Description</label>
      <textarea class="form-textarea" id="tool-desc" placeholder="What does this tool do?"></textarea>
    </div>
    <div class="form-group">
      <label class="form-label">Tool Type</label>
      <div class="tool-type-selector" id="tool-type-selector">
        ${typeOptions}
      </div>
      <input type="hidden" id="tool-type" value="" />
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn btn-primary" id="save-tool">Create Tool</button>
  `);

  document.getElementById('save-tool').onclick = async () => {
    const type = document.getElementById('tool-type').value;
    const data = {
      name: document.getElementById('tool-name').value.trim(),
      description: document.getElementById('tool-desc').value.trim(),
      type: type,
      customerId: document.getElementById('tool-customer').value
    };
    if (!data.name) { showToast('Tool name is required'); return; }
    if (!data.type) { showToast('Select a tool type'); return; }
    await apiFetch('/tools', { method: 'POST', body: JSON.stringify(data) });
    await loadData();
    closeModal();
    renderView(state.currentView);
    showToast('Tool created');
  };
}

function selectToolType(el) {
  document.querySelectorAll('.tool-type-option').forEach(e => e.classList.remove('selected'));
  el.classList.add('selected');
  document.getElementById('tool-type').value = el.dataset.type;
}

function showEditToolModal(id) {
  const t = state.tools.find(x => x.id === id);
  if (!t) return;

  const customerOptions = state.customers.map(c =>
    `<option value="${c.id}" ${c.id === t.customerId ? 'selected' : ''}>${escHtml(c.name)}</option>`
  ).join('');

  const statusOpts = ['draft', 'active', 'archived'].map(s =>
    `<option value="${s}" ${t.status === s ? 'selected' : ''}>${s.charAt(0).toUpperCase() + s.slice(1)}</option>`
  ).join('');

  openModal('Edit Tool', `
    <div class="form-group">
      <label class="form-label">Tool Name</label>
      <input class="form-input" id="tool-name" value="${escHtml(t.name)}" />
    </div>
    <div class="form-group">
      <label class="form-label">Description</label>
      <textarea class="form-textarea" id="tool-desc">${escHtml(t.description)}</textarea>
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Customer</label>
        <select class="form-select" id="tool-customer">${customerOptions}</select>
      </div>
      <div class="form-group">
        <label class="form-label">Status</label>
        <select class="form-select" id="tool-status">${statusOpts}</select>
      </div>
    </div>
    ${t.lastRun ? `
    <div class="form-group">
      <div style="font-size:12px;color:var(--text-muted)">
        Last run: ${new Date(t.lastRun).toLocaleDateString()}
      </div>
    </div>` : ''}
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn btn-primary" id="save-tool">Save</button>
  `);

  document.getElementById('save-tool').onclick = async () => {
    await apiFetch(`/tools/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({
        name: document.getElementById('tool-name').value.trim(),
        description: document.getElementById('tool-desc').value.trim(),
        customerId: document.getElementById('tool-customer').value,
        status: document.getElementById('tool-status').value
      })
    });
    await loadData();
    closeModal();
    renderView(state.currentView);
    showToast('Tool updated');
  };
}

// --- Utility ---
function escHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// --- Router ---
function renderView(view) {
  const headerAction = document.getElementById('header-action');
  switch (view) {
    case 'dashboard': renderDashboard(); break;
    case 'customers': renderCustomers(); break;
    case 'tools': renderTools(); break;
    case 'office': renderOfficeView(); break;
    case 'leads': renderLeadsView(); break;
    case 'tasks': renderTasks(); break;
    case 'calendar': renderCalendar(); break;
    case 'team': renderTeamView(); break;
    case 'settings': renderSettings(); break;
    default: renderDashboard(); break;
  }
}

// --- Office ---
function renderOfficeView() {
  const container = document.getElementById('view-container');
  renderOffice(container);
  document.getElementById('header-action').onclick = null;
  document.getElementById('header-action').textContent = '';
}

// --- Leads ---
function renderLeadsView() {
  const container = document.getElementById('view-container');
  document.getElementById('header-action').onclick = null;
  document.getElementById('header-action').textContent = '';

  apiFetch('/leads/stats').then(stats => {
    apiFetch('/leads').then(leads => {
      const typeOpts = ['all', ...Object.keys(stats.byType || {})].map(t =>
        `<option value="${t}" ${t === 'all' ? 'selected' : ''}>${t === 'all' ? 'All Types' : t + (stats.byType[t] ? ' (' + stats.byType[t] + ')' : '')}</option>`
      ).join('');
      const indOpts = (stats.industries || []).map(i => `<option value="${i}">${i}</option>`).join('');

      container.innerHTML = `
        <!-- Stats -->
        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-label">Total Leads</div>
            <div class="stat-value">${stats.total}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Tier 1 (High Priority)</div>
            <div class="stat-value stat-accent">${stats.tier1}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Tier 2 (Medium)</div>
            <div class="stat-value">${stats.tier2}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Local Service</div>
            <div class="stat-value stat-accent">${stats.byType && stats.byType['Local Service'] || '?'}</div>
          </div>
        </div>

        <!-- Legend -->
        <div style="display:flex;gap:16px;margin-bottom:12px;font-size:12px">
          <span><span class="status-badge active" style="font-size:10px">TIER 1 ★</span> Score 8-10, outdated site</span>
          <span><span class="status-badge draft" style="font-size:10px">TIER 2</span> Score 5-7, moderate opportunity</span>
          <span><span class="status-badge inactive" style="font-size:10px">🔴 CHAIN</span> Chain/franchise — filter out</span>
        </div>

        <div class="data-table">
          <div class="table-header">
            <div class="table-header-left">
              <input type="text" class="table-search" id="lead-search" placeholder="Search leads..." />
              <select class="table-search" id="type-filter" style="width:auto">${typeOpts}</select>
              <select class="table-search" id="industry-filter" style="width:auto">
                <option value="all">All Industries</option>
                ${indOpts}
              </select>
              <select class="table-search" id="tier-filter" style="width:auto">
                <option value="all">All Tiers</option>
                <option value="1">Tier 1 ★</option>
                <option value="2">Tier 2</option>
              </select>
              <select class="table-search" id="status-filter" style="width:auto">
                <option value="all">All Status</option>
                <option value="new">New</option>
                <option value="contacted">Contacted</option>
                <option value="qualified">Qualified</option>
                <option value="rejected">Rejected</option>
              </select>
            </div>
            <button class="btn btn-primary btn-sm" id="run-discovery">🔄 Run Discovery</button>
          </div>
          <div id="lead-list">
            ${leads.length === 0 ? `
              <div class="empty-state">
                <div class="empty-state-icon">🔍</div>
                <div class="empty-state-text">No leads yet</div>
                <div class="empty-state-sub">Run discovery to find businesses without websites in Geauga County</div>
              </div>
            ` : leads
                .sort((a, b) => {
                  // Sort by discoveredAt desc (most recent first)
                  const aDate = a.discoveredAt ? new Date(a.discoveredAt).getTime() : 0;
                  const bDate = b.discoveredAt ? new Date(b.discoveredAt).getTime() : 0;
                  if (bDate !== aDate) return bDate - aDate;
                  // Then by status: new > contacted > qualified > rejected
                  const statusOrder = { new: 0, contacted: 1, qualified: 2, rejected: 3 };
                  return (statusOrder[a.status] || 99) - (statusOrder[b.status] || 99);
                })
                .map(l => `
              <div class="table-row" data-id="${l.id}">
                <div class="col-name" style="flex:2">
                  <div style="font-weight:600">${escHtml(l.businessName)}</div>
                  <div style="font-size:12px;color:var(--text-muted)">${escHtml(l.city || (l.address ? l.address.replace(/,.*/, '') : '') || 'N/A')} ⏺ ${escHtml(l.industry || l.category || '')}</div>
                </div>
                <div class="col-discovered" style="flex:0 0 85px;font-size:12px">${l.discoveredAt ? new Date(l.discoveredAt).toLocaleDateString('en-US', {month:'short', day:'numeric', year:'numeric'}) : '-'}</div>
                <div class="col-industry" style="flex:0 0 90px">
                  <span class="status-badge draft" style="font-size:10px">${escHtml(l.industry || l.category || '?')}</span>
                </div>
                <div class="col-email" style="flex:1;font-size:12px;overflow:hidden;text-overflow:ellipsis">${escHtml(l.email || '—')}</div>
                <div class="col-website" style="flex:0 0 140px;font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${l.website ? `<a href="https://${escHtml(l.website)}" target="_blank" style="color:var(--accent, #EE6C14);text-decoration:none" title="${escHtml(l.website)}">${escHtml(l.website)}</a>` : '—'}</div>
                <div class="col-phone" style="flex:0 0 110px;font-size:12px">${escHtml(l.phone || '—')}</div>
                <div class="col-score" style="flex:0 0 40px;text-align:center;font-weight:600">${l.score || '-'}</div>
                <div class="col-tier" style="flex:0 0 50px">
                  <span class="status-badge ${l.tier === 1 ? 'active' : 'draft'}" style="font-size:10px">${l.tier === 1 ? 'T1 ★' : 'T2'}</span>
                </div>
                <div class="col-status" style="flex:0 0 70px">
                  <span class="status-badge ${l.status}">${l.status}</span>
                </div>
                <div class="col-actions" style="flex:0 0 40px">
                  <button class="btn-icon edit-lead" data-id="${l.id}" title="Edit">✏️</button>
                </div>
              </div>
            `).join('')}
          </div>
        </div>
      `;

      // Search
      document.getElementById('lead-search')?.addEventListener('input', filterLeads);
      document.getElementById('type-filter')?.addEventListener('change', filterLeads);
      document.getElementById('industry-filter')?.addEventListener('change', filterLeads);
      document.getElementById('tier-filter')?.addEventListener('change', filterLeads);
      document.getElementById('status-filter')?.addEventListener('change', filterLeads);

      // Edit lead
      document.querySelectorAll('.edit-lead').forEach(el => {
        el.onclick = (e) => {
          e.stopPropagation();
          const lead = leads.find(l => l.id === el.dataset.id);
          if (lead) showEditLeadModal(lead);
        };
      });

      // Run discovery
      document.getElementById('run-discovery').onclick = async () => {
        const btn = document.getElementById('run-discovery');
        btn.textContent = '⏳ Scanning...';
        btn.disabled = true;
        await apiFetch('/leads/discover', { method: 'POST' }).catch(() => {});
        showToast('Discovery complete. Refresh to see new leads.');
        btn.textContent = '🔄 Run Discovery';
        btn.disabled = false;
      };
    });
  });
}

function filterLeads() {
  const search = document.getElementById('lead-search')?.value.toLowerCase() || '';
  const tier = document.getElementById('tier-filter')?.value || 'all';
  const status = document.getElementById('status-filter')?.value || 'all';
  const type = document.getElementById('type-filter')?.value || 'all';
  const industry = document.getElementById('industry-filter')?.value || 'all';

  document.querySelectorAll('#lead-list .table-row').forEach(row => {
    let show = true;
    const text = row.textContent.toLowerCase();

    if (search && !text.includes(search)) show = false;

    // Tier filter
    if (tier !== 'all') {
      const badges = row.querySelectorAll('.status-badge');
      let hasTier = false;
      badges.forEach(b => {
        if ((tier === '1' && b.textContent.includes('T1')) || (tier === '2' && b.textContent.includes('T2'))) hasTier = true;
      });
      if (!hasTier) show = false;
    }

    // Status filter
    if (status !== 'all') {
      const badges = row.querySelectorAll('.status-badge');
      let hasStatus = false;
      badges.forEach(b => { if (b.textContent.trim() === status) hasStatus = true; });
      if (!hasStatus) show = false;
    }

    // Type filter
    if (type !== 'all' && !text.includes(type.toLowerCase())) show = false;

    // Industry filter
    if (industry !== 'all' && !text.includes(industry.toLowerCase())) show = false;

    row.style.display = show ? '' : 'none';
  });
}

function showEditLeadModal(lead) {
  const statusOpts = ['new', 'contacted', 'qualified', 'rejected'].map(s =>
    `<option value="${s}" ${lead.status === s ? 'selected' : ''}>${s.charAt(0).toUpperCase() + s.slice(1)}</option>`
  ).join('');
  const typeOpts = ['Local Service', 'Chain / Franchise', 'Retail / Ecommerce', 'Unknown'].map(t =>
    `<option value="${t}" ${lead.businessType === t ? 'selected' : ''}>${t}</option>`
  ).join('');

  openModal('Edit Lead', `
    <div class="form-group">
      <label class="form-label">Business Name</label>
      <input class="form-input" id="lead-name" value="${escHtml(lead.businessName)}" />
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Industry</label>
        <input class="form-input" id="lead-industry" value="${escHtml(lead.industry || lead.category || '')}" />
      </div>
      <div class="form-group">
        <label class="form-label">Business Type</label>
        <select class="form-select" id="lead-type">${typeOpts}</select>
      </div>
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Status</label>
        <select class="form-select" id="lead-status">${statusOpts}</select>
      </div>
      <div class="form-group">
        <label class="form-label">Score</label>
        <input class="form-input" id="lead-score" type="number" min="0" max="10" value="${lead.score || 0}" />
      </div>
    </div>
    <div class="form-group">
      <label class="form-label">City</label>
      <input class="form-input" id="lead-city" value="${escHtml(lead.city || '')}" />
    </div>
    <div class="form-group">
      <label class="form-label">Address</label>
      <input class="form-input" id="lead-address" value="${escHtml(lead.address)}" />
    </div>
    <div class="form-group">
      <label class="form-label">Phone</label>
      <input class="form-input" id="lead-phone" value="${escHtml(lead.phone)}" />
    </div>
    <div class="form-group">
      <label class="form-label">Email</label>
      <input class="form-input" id="lead-email" value="${escHtml(lead.email || '')}" />
    </div>
    <div class="form-group">
      <label class="form-label">Website</label>
      <input class="form-input" id="lead-website" value="${escHtml(lead.website || '')}" />
    </div>
    <div class="form-group">
      <label class="form-label">Notes</label>
      <textarea class="form-textarea" id="lead-notes" rows="3">${escHtml(lead.notes || '')}</textarea>
    </div>
    <div style="font-size:12px;color:var(--text-muted)">
      <span style="margin-right:16px">Quality: ${escHtml(lead.websiteQuality || 'N/A')}</span>
      <span style="margin-right:16px">Email: ${escHtml(lead.emailType || 'N/A')}</span>
      <span>Founded: ${new Date(lead.discoveredAt).toLocaleDateString()}</span>
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn btn-primary" id="save-lead">Save</button>
  `);

  document.getElementById('save-lead').onclick = async () => {
    await apiFetch('/leads/' + lead.id, {
      method: 'PATCH',
      body: JSON.stringify({
        businessName: document.getElementById('lead-name').value.trim(),
        industry: document.getElementById('lead-industry').value.trim(),
        businessType: document.getElementById('lead-type').value,
        city: document.getElementById('lead-city').value.trim(),
        address: document.getElementById('lead-address').value.trim(),
        phone: document.getElementById('lead-phone').value.trim(),
        email: document.getElementById('lead-email').value.trim(),
        website: document.getElementById('lead-website').value.trim() || null,
        score: parseInt(document.getElementById('lead-score').value) || 0,
        status: document.getElementById('lead-status').value,
        notes: document.getElementById('lead-notes').value.trim()
      })
    });
    closeModal();
    renderLeadsView();
    showToast('Lead updated');
  };
}

// --- Team ---
function renderTeamView() {
  const container = document.getElementById('view-container');
  document.getElementById('header-action').onclick = null;
  document.getElementById('header-action').textContent = '';

  const agents = [
    {
      id: 'beaker', name: 'Beaker', emoji: '🧪', role: 'Lead Assistant',
      status: state.dashboard ? 'active' : 'unknown',
      capabilities: ['Coordinates operations', 'Delegates tasks to sub-agents', 'Manages system health', 'Monitors email & calendar', 'Proactive problem solving'],
      description: 'Your primary interface. Beaker coordinates the entire agent organization, delegates work, monitors systems, and keeps everything running 24/7.'
    },
    {
      id: 'walter', name: 'Walter', emoji: '👨‍💻', role: 'Senior Developer',
      status: 'active',
      capabilities: ['Full-stack development', 'Python, Node.js, SQLite', 'Web app architecture', 'Test-driven development', 'Idempotent builds'],
      description: 'Grizzled veteran developer. Builds, debugs, refactors, and ships. Clean code over clever code. Pragmatic and production-focused.'
    },
    {
      id: 'rowlf', name: 'Rowlf', emoji: '🎯', role: 'Marketing Strategist',
      status: 'active',
      capabilities: ['Campaign strategy', '30/60/90 day planning', 'Multi-channel promotion', 'Monetization planning', 'Partnership development'],
      description: 'Digital marketing strategist. Builds comprehensive campaign plans, identifies partnership opportunities, and drives measurable growth.'
    },
    {
      id: 'piggy', name: 'Piggy', emoji: '✍️', role: 'Content Writer',
      status: 'active',
      capabilities: ['SEO-optimized blog posts', 'Email newsletters', 'Social media content', 'Landing page copy', 'Brand voice consistency'],
      description: 'Professional content writer for Golden Path SEO. Turns research into engaging, authoritative content that drives traffic and builds trust.'
    },
    {
      id: 'scooter', name: 'Scooter', emoji: '🔍', role: 'Research Agent',
      status: 'active',
      capabilities: ['Market research', 'Competitor analysis', 'Trend identification', 'Data compilation', 'SEO opportunity discovery'],
      description: 'Deep research specialist. Digs into markets, competitors, and trends to find the data that drives every strategic decision.'
    },
    {
      id: 'rawlf', name: 'Rawlf', emoji: '⚙️', role: 'Operations',
      status: 'active',
      capabilities: ['Workflow optimization', 'System monitoring', 'Process automation', 'Queue management', 'Quality assurance'],
      description: 'Operations agent. Keeps the machinery running smoothly — workflows, automation, and systems integration.'
    },
    {
      id: 'sam', name: 'Sam', emoji: '📡', role: 'Monitor & Alerting',
      status: 'active',
      capabilities: ['System health monitoring', 'Uptime verification', 'Cron job tracking', 'Data integrity checks', 'Alerting & escalation'],
      description: 'Quiet watch dog. Watches everything — system health, agent status, data integrity, cron jobs. Stays silent when things are fine, speaks up when they are not.'
    }
  ];

  const activeCount = agents.filter(a => a.status === 'active').length;

  container.innerHTML = `
    <!-- Mission Statement -->
    <div class="mission-card">
      <div class="mission-icon">🚀</div>
      <div class="mission-content">
        <h2>The Mission</h2>
        <p class="mission-text">
          Build an autonomous organization of AI agents that work 24/7 to produce value for 
          <strong>Golden Path SEO</strong> and its customers. No downtime. No excuses. Just 
          relentless execution — research, build, write, market, optimize — all running 
          in parallel, all the time.
        </p>
        <div class="mission-metrics">
          <div class="mission-metric">
            <span class="metric-value">${agents.length}</span>
            <span class="metric-label">Agents</span>
          </div>
          <div class="mission-metric">
            <span class="metric-value">24/7</span>
            <span class="metric-label">Availability</span>
          </div>
          <div class="mission-metric">
            <span class="metric-value">${activeCount}</span>
            <span class="metric-label">Active</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Agent Roster -->
    <div class="section-title">Agent Roster</div>
    <div class="agent-grid">
      ${agents.map(a => `
        <div class="agent-card" data-id="${a.id}">
          <div class="agent-card-header">
            <div class="agent-avatar">${a.emoji}</div>
            <div>
              <div class="agent-name">${a.name}</div>
              <div class="agent-role">${a.role}</div>
            </div>
            <span class="status-badge ${a.status}">${a.status}</span>
          </div>
          <p class="agent-desc">${a.description}</p>
          <div class="agent-capabilities">
            <div class="caps-title">Capabilities</div>
            ${a.capabilities.map(c => `<div class="cap-tag">${c}</div>`).join('')}
          </div>
        </div>
      `).join('')}
    </div>
  `;
}

// --- Tasks (Kanban) ---

let dragTaskId = null;

async function loadTasks() {
  return apiFetch('/tasks');
}

function renderTasks() {
  const container = document.getElementById('view-container');
  container.innerHTML = `
    <style>
      .kanban-board { display: flex; gap: 16px; height: 100%; min-height: calc(100vh - 160px); overflow-x: auto; padding-bottom: 16px; }
      .kanban-col { flex: 1; min-width: 240px; max-width: 320px; display: flex; flex-direction: column; }
      .kanban-col-header { display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; margin-bottom: 8px; border-radius: 8px; font-size: 13px; font-weight: 600; letter-spacing: 0.2px; }
      .kanban-col-header .count { font-weight: 400; opacity: 0.6; font-size: 12px; }
      .kanban-col-body { flex: 1; display: flex; flex-direction: column; gap: 8px; padding: 4px; min-height: 60px; border-radius: 8px; transition: background 0.15s; }
      .kanban-col-body.drag-over { background: rgba(238,108,20,0.08); }
      .col-backlog .kanban-col-header { background: rgba(92,92,102,0.2); color: var(--text-secondary); }
      .col-in_progress .kanban-col-header { background: rgba(238,108,20,0.15); color: var(--accent); }
      .col-review .kanban-col-header { background: rgba(245,158,11,0.15); color: var(--warning); }
      .col-done .kanban-col-header { background: rgba(34,197,94,0.15); color: var(--success); }
      .task-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: 8px; padding: 12px; cursor: grab; transition: all 0.15s; }
      .task-card:hover { border-color: var(--border-light); box-shadow: 0 2px 8px rgba(0,0,0,0.3); }
      .task-card:active { cursor: grabbing; }
      .task-card.dragging { opacity: 0.4; }
      .task-title { font-size: 13px; font-weight: 500; color: var(--text-primary); margin-bottom: 6px; line-height: 1.4; }
      .task-meta { display: flex; align-items: center; gap: 8px; font-size: 11px; color: var(--text-muted); }
      .priority-badge { padding: 1px 6px; border-radius: 4px; font-size: 10px; font-weight: 600; text-transform: uppercase; }
      .priority-high { background: rgba(239,68,68,0.12); color: var(--danger); }
      .priority-medium { background: rgba(245,158,11,0.12); color: var(--warning); }
      .priority-low { background: rgba(92,92,102,0.15); color: var(--text-muted); }
      .task-actions { opacity: 0; transition: opacity 0.15s; }
      .task-card:hover .task-actions { opacity: 1; }
      .empty-col { text-align: center; padding: 24px 12px; color: var(--text-muted); font-size: 12px; border: 1px dashed var(--border); border-radius: 8px; }
    </style>
    <div class="kanban-board" id="kanban-board"></div>
  `;
  
  document.getElementById('header-action').textContent = '+ New Task';
  document.getElementById('header-action').onclick = showNewTaskModal;
  
  renderKanbanBoard();
}

async function renderKanbanBoard() {
  const tasks = await loadTasks();
  const columns = [
    { id: 'backlog', label: 'Backlog', icon: '📋' },
    { id: 'in_progress', label: 'In Progress', icon: '⚡' },
    { id: 'review', label: 'Review', icon: '👀' },
    { id: 'done', label: 'Done', icon: '✅' }
  ];
  
  const board = document.getElementById('kanban-board');
  board.innerHTML = columns.map(col => {
    const colTasks = tasks.filter(t => t.status === col.id);
    return `
      <div class="kanban-col col-${col.id}" data-col="${col.id}">
        <div class="kanban-col-header">
          <span>${col.icon} ${col.label}</span>
          <span class="count">${colTasks.length}</span>
        </div>
        <div class="kanban-col-body" data-col="${col.id}"
             ondragover="event.preventDefault(); this.classList.add('drag-over');"
             ondragleave="this.classList.remove('drag-over');"
             ondrop="handleDrop(event, '${col.id}')">
          ${colTasks.length ? colTasks.map(task => renderTaskCard(task)).join('') : '<div class="empty-col">Drop tasks here</div>'}
        </div>
      </div>
    `;
  }).join('');
}

function renderTaskCard(task) {
  const done = task.subtasks ? task.subtasks.filter(s => s.done).length : 0;
  const total = task.subtasks ? task.subtasks.length : 0;
  
  // Scope badge
  const scopeHtml = task.scope === 'internal'
    ? '<span style="font-size:10px;padding:1px 5px;border-radius:4px;background:rgba(238,108,20,0.12);color:#EE6C14;margin-right:6px">🧪 GP</span>'
    : task.customerName
      ? `<span style="font-size:10px;padding:1px 5px;border-radius:4px;background:rgba(92,92,102,0.2);color:var(--text-muted);margin-right:6px">${escapeHtml(task.customerName)}</span>`
      : '';
  
  return `
    <div class="task-card" draggable="true" data-id="${task.id}"
         ondragstart="dragTask(event, '${task.id}')"
         ondragend="event.target.classList.remove('dragging')"
         onclick="openTaskDetail('${task.id}')">
      <div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap">
        <div class="task-title">${scopeHtml}${escapeHtml(task.title)}</div>
        <div class="task-actions">
          <button class="btn-icon" onclick="event.stopPropagation(); deleteTask('${task.id}')" title="Delete">×</button>
        </div>
      </div>
      <div class="task-meta">
        <span class="priority-badge priority-${task.priority || 'medium'}">${task.priority || 'medium'}</span>
        ${total > 0 ? `<span>${done}/${total}</span>` : ''}
        <span style="flex:1;text-align:right">${timeAgo(task.createdAt)}</span>
      </div>
    </div>
  `;
}

function dragTask(e, id) {
  dragTaskId = id;
  e.target.classList.add('dragging');
}

async function handleDrop(e, newStatus) {
  e.preventDefault();
  e.currentTarget.classList.remove('drag-over');
  if (!dragTaskId) return;
  await apiFetch('/tasks/' + dragTaskId, {
    method: 'PUT',
    body: JSON.stringify({ status: newStatus })
  });
  dragTaskId = null;
  renderKanbanBoard();
  showToast('Task moved to ' + newStatus.replace('_', ' '));
}

function showNewTaskModal() {
  const todayStr = new Date().toISOString().split('T')[0];
  const custOptions = state.customers.map(c => `<option value="${c.id}" data-name="${escapeHtml(c.name)}">${escapeHtml(c.name)} (${c.industry || ''})</option>`).join('');
  openModal('New Task', `
    <div class="form-group">
      <label class="form-label">Scope</label>
      <select class="form-select" id="task-scope" onchange="toggleTaskScope()">
        <option value="internal">🧪 Internal — Golden Path SEO</option>
        <option value="customer">👤 For a customer</option>
      </select>
    </div>
    <div class="form-group" id="customer-picker" style="display:none">
      <label class="form-label">Customer</label>
      <select class="form-select" id="task-customer">
        ${custOptions}
      </select>
    </div>
    <div class="form-group">
      <label class="form-label">Title</label>
      <input class="form-input" id="task-title" placeholder="What needs to be done?" autofocus />
    </div>
    <div class="form-group">
      <label class="form-label">Description</label>
      <textarea class="form-textarea" id="task-desc" placeholder="Optional details..."></textarea>
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Priority</label>
        <select class="form-select" id="task-priority">
          <option value="low">Low</option>
          <option value="medium" selected>Medium</option>
          <option value="high">High</option>
        </select>
      </div>
      <div class="form-group">
        <label class="form-label">Due Date</label>
        <input class="form-input" type="date" id="task-duedate" value="${todayStr}" />
      </div>
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn btn-primary" onclick="createTask()">Create Task</button>
  `);
  setTimeout(() => document.getElementById('task-title')?.focus(), 100);
}

function toggleTaskScope() {
  const scope = document.getElementById('task-scope')?.value;
  const picker = document.getElementById('customer-picker');
  if (picker) picker.style.display = scope === 'customer' ? 'block' : 'none';
}

async function createTask() {
  const title = document.getElementById('task-title').value.trim();
  if (!title) return showToast('Title is required');
  const dueDate = document.getElementById('task-duedate')?.value || '';
  const scope = document.getElementById('task-scope')?.value || 'internal';
  let customerId = null;
  let customerName = null;
  if (scope === 'customer') {
    const sel = document.getElementById('task-customer');
    customerId = sel?.value || null;
    const opt = sel?.selectedOptions?.[0];
    customerName = opt?.getAttribute('data-name') || null;
  }
  await apiFetch('/tasks', {
    method: 'POST',
    body: JSON.stringify({
      title,
      description: document.getElementById('task-desc').value.trim(),
      priority: document.getElementById('task-priority').value,
      dueDate: dueDate || undefined,
      scope,
      customerId,
      customerName
    })
  });
  closeModal();
  if (state.currentView === 'calendar') renderCalendarGrid();
  else renderKanbanBoard();
  showToast('Task created');
}

async function deleteTask(id) {
  if (!confirm('Delete this task?')) return;
  await apiFetch('/tasks/' + id, { method: 'DELETE' });
  renderKanbanBoard();
}

async function openTaskDetail(id) {
  const tasks = await loadTasks();
  const task = tasks.find(t => t.id === id);
  if (!task) return;

  const dueDateStr = task.dueDate ? new Date(task.dueDate).toLocaleDateString('en-US', { weekday: 'short', year: 'numeric', month: 'short', day: 'numeric' }) : 'No due date';

  const subsHtml = (task.subtasks || []).map((s, i) => `
    <label style="display:flex;align-items:center;gap:8px;padding:6px 8px;border-radius:6px;cursor:pointer;transition:background 0.15s"
           onmouseover="this.style.background='rgba(255,255,255,0.04'" onmouseout="this.style.background='transparent'">
      <input type="checkbox" ${s.done ? 'checked' : ''} onchange="toggleSubtask('${task.id}', ${i})" style="accent-color:#EE6C14" />
      <span style="${s.done ? 'text-decoration:line-through;opacity:0.5' : ''}">${escapeHtml(s.title)}</span>
    </label>
  `).join('') || '<div style="color:var(--text-muted);font-size:13px;padding:8px">No subtasks</div>';
  
  // Scope badge for detail header
  const scopeLabel = task.scope === 'internal'
    ? '<span style="font-size:11px;padding:2px 6px;border-radius:4px;background:rgba(238,108,20,0.12);color:#EE6C14">🧪 Golden Path SEO</span>'
    : task.customerName
      ? `<span style="font-size:11px;padding:2px 6px;border-radius:4px;background:rgba(59,130,246,0.12);color:#60a5fa">👤 ${escapeHtml(task.customerName)}</span>`
      : '<span style="font-size:11px;padding:2px 6px;border-radius:4px;background:rgba(92,92,102,0.2);color:var(--text-muted)">Unassigned</span>';
  
  const custOptions = state.customers.map(c => `<option value="${c.id}" data-name="${escapeHtml(c.name)}" ${c.id === task.customerId ? 'selected' : ''}>${escapeHtml(c.name)}</option>`).join('');

  openModal('Task: ' + escapeHtml(task.title), `
    <div style="margin-bottom:12px;display:flex;align-items:center;gap:8px;flex-wrap:wrap">
      ${scopeLabel}
      <span class="priority-badge priority-${task.priority}" style="margin-right:4px">${task.priority}</span>
      <span style="color:var(--text-muted);font-size:12px">${task.status.replace('_', ' ')}</span>
      <span style="color:var(--text-muted);font-size:12px">·</span>
      <span style="color:var(--text-muted);font-size:12px">📅 ${dueDateStr}</span>
    </div>
    ${task.description ? '<p style="color:var(--text-secondary);font-size:13px;line-height:1.6;margin-bottom:16px">' + escapeHtml(task.description) + '</p>' : ''}
    <div class="form-group">
      <label class="form-label">Scope</label>
      <select class="form-select" id="task-scope" onchange="toggleDetailTaskScope('${task.id}')">
        <option value="internal" ${task.scope !== 'customer' ? 'selected' : ''}>🧪 Internal — Golden Path SEO</option>
        <option value="customer" ${task.scope === 'customer' ? 'selected' : ''}>👤 For a customer</option>
      </select>
    </div>
    <div class="form-group" id="detail-customer-picker" style="display:${task.scope === 'customer' ? 'block' : 'none'}">
      <label class="form-label">Customer</label>
      <select class="form-select" id="task-customer" onchange="updateTaskCustomer('${task.id}')">
        ${custOptions}
      </select>
    </div>
    <div class="form-label">Subtasks</div>
    <div style="margin-bottom:16px">${subsHtml}</div>
    <div class="form-group">
      <div style="display:flex;gap:8px">
        <input class="form-input" id="new-subtask-title" placeholder="Add subtask..." style="flex:1" />
        <button class="btn btn-primary btn-sm" onclick="addSubtask('${task.id}')">Add</button>
      </div>
    </div>
    <div class="form-group">
      <label class="form-label">Due Date</label>
      <input class="form-input" type="date" id="task-duedate" value="${task.dueDate || ''}" onchange="updateTaskDueDate('${task.id}')" />
    </div>
    <div class="form-group">
      <label class="form-label">Move to</label>
      <select class="form-select" id="task-status" onchange="changeTaskStatus('${task.id}')">
        <option value="backlog" ${task.status === 'backlog' ? 'selected' : ''}>Backlog</option>
        <option value="in_progress" ${task.status === 'in_progress' ? 'selected' : ''}>In Progress</option>
        <option value="review" ${task.status === 'review' ? 'selected' : ''}>Review</option>
        <option value="done" ${task.status === 'done' ? 'selected' : ''}>Done</option>
      </select>
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Close</button>
  `);
}

async function toggleSubtask(taskId, subIndex) {
  const tasks = await loadTasks();
  const task = tasks.find(t => t.id === taskId);
  if (!task) return;
  task.subtasks[subIndex].done = !task.subtasks[subIndex].done;
  await apiFetch('/tasks/' + taskId, {
    method: 'PUT',
    body: JSON.stringify({ subtasks: task.subtasks })
  });
  renderKanbanBoard();
  openTaskDetail(taskId);
}

async function addSubtask(taskId) {
  const title = document.getElementById('new-subtask-title').value.trim();
  if (!title) return;
  const tasks = await loadTasks();
  const task = tasks.find(t => t.id === taskId);
  if (!task) return;
  task.subtasks.push({ id: 'sub_' + Date.now(), title, done: false });
  await apiFetch('/tasks/' + taskId, {
    method: 'PUT',
    body: JSON.stringify({ subtasks: task.subtasks })
  });
  renderKanbanBoard();
  openTaskDetail(taskId);
}

async function changeTaskStatus(taskId) {
  const status = document.getElementById('task-status').value;
  await apiFetch('/tasks/' + taskId, {
    method: 'PUT',
    body: JSON.stringify({ status })
  });
  closeModal();
  if (state.currentView === 'calendar') renderCalendarGrid();
  else renderKanbanBoard();
  showToast('Task moved to ' + status.replace('_', ' '));
}

async function updateTaskDueDate(taskId) {
  const dueDate = document.getElementById('task-duedate').value;
  await apiFetch('/tasks/' + taskId, {
    method: 'PUT',
    body: JSON.stringify({ dueDate: dueDate || null })
  });
  if (state.currentView === 'calendar') renderCalendarGrid();
  showToast('Due date updated');
}

async function toggleDetailTaskScope(taskId) {
  const scope = document.getElementById('task-scope').value;
  const picker = document.getElementById('detail-customer-picker');
  if (picker) picker.style.display = scope === 'customer' ? 'block' : 'none';

  if (scope === 'internal') {
    await apiFetch('/tasks/' + taskId, {
      method: 'PUT',
      body: JSON.stringify({ scope: 'internal', customerId: null, customerName: null })
    });
    if (state.currentView === 'calendar') renderCalendarGrid();
    else renderKanbanBoard();
    showToast('Task set to internal');
  }
}

async function updateTaskCustomer(taskId) {
  const sel = document.getElementById('task-customer');
  const customerId = sel.value;
  const customerName = sel.selectedOptions[0]?.getAttribute('data-name') || '';
  await apiFetch('/tasks/' + taskId, {
    method: 'PUT',
    body: JSON.stringify({ scope: 'customer', customerId, customerName })
  });
  if (state.currentView === 'calendar') renderCalendarGrid();
  else renderKanbanBoard();
  showToast('Task assigned to ' + customerName);
}

  // ── Calendar View ──

let calendarState = { year: new Date().getFullYear(), month: new Date().getMonth() };

function renderCalendar() {
  const container = document.getElementById('view-container');
  container.innerHTML = `
    <style>
      .cal-wrap { max-width: 900px; margin: 0 auto; }
      .cal-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 20px; }
      .cal-header h2 { font-size: 20px; font-weight: 600; color: var(--text-primary); }
      .cal-nav { display: flex; gap: 8px; }
      .cal-nav button { background: var(--bg-card); border: 1px solid var(--border); color: var(--text-secondary); padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 13px; transition: all 0.15s; }
      .cal-nav button:hover { border-color: var(--accent); color: var(--accent); }
      .cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px; background: var(--border); border-radius: 8px; overflow: hidden; }
      .cal-day-header { background: var(--bg-secondary); padding: 8px; text-align: center; font-size: 11px; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.5px; }
      .cal-day { background: var(--bg-card); min-height: 90px; padding: 4px; transition: background 0.15s; cursor: pointer; position: relative; }
      .cal-day:hover { background: rgba(238,108,20,0.06); }
      .cal-day.other-month { opacity: 0.3; }
      .cal-day.today { background: rgba(238,108,20,0.08); }
      .cal-day-num { font-size: 12px; font-weight: 500; color: var(--text-secondary); padding: 2px 4px; margin-bottom: 2px; }
      .cal-day.today .cal-day-num { color: var(--accent); font-weight: 700; }
      .cal-task { font-size: 10px; padding: 1px 4px; margin-bottom: 1px; border-radius: 3px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; transition: opacity 0.15s; }
      .cal-task:hover { opacity: 0.8; }
      .cal-task.high { background: rgba(239,68,68,0.15); color: #f87171; }
      .cal-task.medium { background: rgba(245,158,11,0.15); color: #fbbf24; }
      .cal-task.low { background: rgba(92,92,102,0.2); color: var(--text-muted); }
      .cal-task.done { text-decoration: line-through; opacity: 0.4; }
      .cal-upcoming { margin-top: 24px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 8px; padding: 16px; }
      .cal-upcoming h3 { font-size: 14px; font-weight: 600; color: var(--text-primary); margin-bottom: 12px; }
      .cal-upcoming-item { display: flex; align-items: center; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--border); font-size: 13px; }
      .cal-upcoming-item:last-child { border-bottom: none; }
      .cal-upcoming-item .date-tag { font-size: 11px; color: var(--text-muted); min-width: 60px; }
      .cal-upcoming-item .title { flex: 1; color: var(--text-primary); }
      .cal-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
      .cal-dot.high { background: #f87171; }
      .cal-dot.medium { background: #fbbf24; }
      .cal-dot.low { background: var(--text-muted); }
    </style>
    <div class="cal-wrap" id="cal-wrap"></div>
  `;

  document.getElementById('header-action').textContent = '+ New Task';
  document.getElementById('header-action').onclick = showNewTaskModal;

  renderCalendarGrid();
}

async function renderCalendarGrid() {
  const { year, month } = calendarState;
  const tasks = await loadTasks();
  const wrap = document.getElementById('cal-wrap');

  const monthNames = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  const firstDay = new Date(year, month, 1);
  const lastDay = new Date(year, month + 1, 0);
  const startOffset = firstDay.getDay(); // 0=Sun
  const totalDays = lastDay.getDate();
  const prevMonthDays = new Date(year, month, 0).getDate();

  const today = new Date();
  const todayStr = today.toISOString().split('T')[0];

  // Build task map: dateStr -> tasks[]
  const taskMap = {};
  for (const t of tasks) {
    const due = t.dueDate || t.createdAt.split('T')[0];
    if (!taskMap[due]) taskMap[due] = [];
    taskMap[due].push(t);
  }

  // Header
  let html = `
    <div class="cal-header">
      <h2>${monthNames[month]} ${year}</h2>
      <div class="cal-nav">
        <button onclick="calendarState.month--; if(calendarState.month<0){calendarState.month=11;calendarState.year--;} renderCalendarGrid()">◀ Prev</button>
        <button onclick="const n=new Date();calendarState.month=n.getMonth();calendarState.year=n.getFullYear();renderCalendarGrid()">Today</button>
        <button onclick="calendarState.month++; if(calendarState.month>11){calendarState.month=0;calendarState.year++;} renderCalendarGrid()">Next ▶</button>
      </div>
    </div>
    <div class="cal-grid">
  `;

  // Day headers
  const dayNames = ['Sun','Mon','Tue','Wed','Thu','Fri','Sat'];
  for (const d of dayNames) html += `<div class="cal-day-header">${d}</div>`;

  // Previous month days (padding)
  for (let i = 0; i < startOffset; i++) {
    const day = prevMonthDays - startOffset + 1 + i;
    html += `<div class="cal-day other-month"><div class="cal-day-num">${day}</div></div>`;
  }

  // Current month days
  for (let d = 1; d <= totalDays; d++) {
    const dateStr = `${year}-${String(month+1).padStart(2,'0')}-${String(d).padStart(2,'0')}`;
    const isToday = dateStr === todayStr;
    const dayTasks = taskMap[dateStr] || [];

    html += `<div class="cal-day ${isToday ? 'today' : ''}" onclick="createTaskForDate('${dateStr}')">`;
    html += `<div class="cal-day-num">${d}</div>`;
    for (const t of dayTasks.slice(0, 4)) {
      const cls = t.status === 'done' ? 'done' : t.priority || 'low';
      const scopeTag = t.scope === 'internal' ? '🧪' : (t.customerName ? '👤' : '');
      html += `<div class="cal-task ${cls}" onclick="event.stopPropagation();openTaskDetail('${t.id}')" title="${escapeHtml(t.title)}">${scopeTag} ${escapeHtml(t.title)}</div>`;
    }
    if (dayTasks.length > 4) html += `<div style="font-size:9px;color:var(--text-muted);padding:0 4px">+${dayTasks.length - 4} more</div>`;
    html += `</div>`;
  }

  // Next month days (fill remaining)
  const cellsUsed = startOffset + totalDays;
  const remaining = (7 - cellsUsed % 7) % 7;
  for (let d = 1; d <= remaining; d++) {
    html += `<div class="cal-day other-month"><div class="cal-day-num">${d}</div></div>`;
  }

  html += `</div>`; // end grid

  // Upcoming tasks
  const now = new Date();
  const upcoming = tasks
    .filter(t => {
      if (t.status === 'done') return false;
      const due = t.dueDate || t.createdAt.split('T')[0];
      if (!due) return false;
      const d = new Date(due);
      const diff = (d - now) / (1000 * 60 * 60 * 24);
      return diff >= -1 && diff <= 7;
    })
    .sort((a, b) => {
      const da = a.dueDate || a.createdAt;
      const db = b.dueDate || b.createdAt;
      return da.localeCompare(db);
    });

  if (upcoming.length) {
    html += `<div class="cal-upcoming"><h3>📅 Upcoming (next 7 days)</h3>`;
    for (const t of upcoming) {
      const due = t.dueDate || t.createdAt.split('T')[0];
      const d = new Date(due);
      const diff = Math.round((d - now) / (1000 * 60 * 60 * 24));
      let label = due;
      if (diff === 0) label = 'Today';
      else if (diff === 1) label = 'Tomorrow';
      else if (diff === -1) label = 'Yesterday';
      else if (diff < 7 && diff > 1) label = dayNames[d.getDay()];
      html += `
        <div class="cal-upcoming-item">
          <span class="date-tag">${label}</span>
          <span class="cal-dot ${t.priority || 'low'}"></span>
          <span class="title">${t.scope === 'internal' ? '🧪 ' : t.customerName ? '👤 ' : ''}${escapeHtml(t.title)}</span>
          <span style="font-size:11px;color:var(--text-muted)">${t.status.replace('_',' ')}</span>
        </div>
      `;
    }
    html += `</div>`;
  }

  wrap.innerHTML = html;
}

function createTaskForDate(dateStr) {
  const custOptions = state.customers.map(c => `<option value="${c.id}" data-name="${escapeHtml(c.name)}">${escapeHtml(c.name)} (${c.industry || ''})</option>`).join('');
  openModal('New Task', `
    <div class="form-group">
      <label class="form-label">Scope</label>
      <select class="form-select" id="task-scope" onchange="toggleTaskScope()">
        <option value="internal">🧪 Internal — Golden Path SEO</option>
        <option value="customer">👤 For a customer</option>
      </select>
    </div>
    <div class="form-group" id="customer-picker" style="display:none">
      <label class="form-label">Customer</label>
      <select class="form-select" id="task-customer">
        ${custOptions}
      </select>
    </div>
    <div class="form-group">
      <label class="form-label">Title</label>
      <input class="form-input" id="task-title" placeholder="What needs to be done?" autofocus />
    </div>
    <div class="form-group">
      <label class="form-label">Description</label>
      <textarea class="form-textarea" id="task-desc" placeholder="Optional details..."></textarea>
    </div>
    <div class="form-row">
      <div class="form-group">
        <label class="form-label">Priority</label>
        <select class="form-select" id="task-priority">
          <option value="low">Low</option>
          <option value="medium" selected>Medium</option>
          <option value="high">High</option>
        </select>
      </div>
      <div class="form-group">
        <label class="form-label">Due Date</label>
        <input class="form-input" type="date" id="task-duedate" value="${dateStr}" />
      </div>
    </div>
  `, `
    <button class="btn btn-secondary" onclick="closeModal()">Cancel</button>
    <button class="btn btn-primary" onclick="createTask()">Create Task</button>
  `);
  setTimeout(() => document.getElementById('task-title')?.focus(), 100);
}

function escapeHtml(text) {
  const d = document.createElement('div');
  d.textContent = text;
  return d.innerHTML;
}

function timeAgo(dateStr) {
  if (!dateStr) return '';
  const diff = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diff / 60000);
  if (mins < 1) return 'just now';
  if (mins < 60) return mins + 'm ago';
  const hours = Math.floor(mins / 60);
  if (hours < 24) return hours + 'h ago';
  const days = Math.floor(hours / 24);
  return days + 'd ago';
}

// --- Init ---
async function init() {
  await loadData();
  handleNav();
  window.addEventListener('hashchange', handleNav);
}

init();