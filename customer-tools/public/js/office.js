/* === Office View — Pixel Art Agent Office === */
class PixelOffice {
  constructor(containerEl) {
    this.container = containerEl;
    this.canvas = null;
    this.ctx = null;
    this.agents = [];
    this.frame = 0;
    this.animId = null;
    this.P = 4; // pixel size multiplier
    this.floorTiles = [];
    this.init();
  }

  init() {
    this.container.innerHTML = '';
    const wrapper = document.createElement('div');
    wrapper.className = 'office-wrapper';

    this.canvas = document.createElement('canvas');
    this.canvas.className = 'office-canvas';
    this.canvas.width = 960;
    this.canvas.height = 540;
    this.ctx = this.canvas.getContext('2d');

    wrapper.appendChild(this.canvas);
    this.container.appendChild(wrapper);

    this.defineAgents();
    this.generateFloor();
    this.startLoop();
  }

  defineAgents() {
    this.agents = [
      {
        id: 'beaker',
        name: 'Beaker',
        title: 'Lead Assistant',
        emoji: '🧪',
        deskX: 120, deskY: 100,
        color: '#EE6C14',
        bodyColor: '#FFFFFF',
        hairColor: '#8B4513',
        skinColor: '#FFD5B8',
        legColor: '#444',
        status: 'working',
        task: 'Coordinating operations',
        sprite: this.makeSprite([
          '..CCC...',
          '.CCCCC..',
          'CFFFFFFC',
          'CSFFFS.C',
          'SFFFFFFS',
          'CFFFFFFC',
          '.CFFFC..',
          '.CBBBC..',
          '.CBBBC..',
          '.C.B.C..',
          '.L.L.L..',
          '..L.L...',
        ], { C: '#8B4513', F: '#FFFFFF', S: '#AADDFF', B: '#333', L: '#444' })
      },
      {
        id: 'walter',
        name: 'Walter',
        title: 'Senior Developer',
        emoji: '👨‍💻',
        deskX: 340, deskY: 80,
        color: '#3B82F6',
        bodyColor: '#6B7280',
        hairColor: '#4A3728',
        skinColor: '#F0C8A0',
        legColor: '#374151',
        status: 'working',
        task: 'Building website SPA',
        sprite: this.makeSprite([
          '..HHH...',
          '.HHHHH..',
          'HSSSSSH.',
          'SWW SWW.',
          '.HSSSH..',
          'SSBBSBSS',
          'SSBBSBSS',
          'SSBBSBSS',
          '.SBBBS..',
          '.S.B.S..',
          'LL.L.LL.',
          '.LL.LL..',
        ], { H: '#4A3728', S: '#6B7280', W: '#F0C8A0', B: '#475569', L: '#374151' })
      },
      {
        id: 'rowlf',
        name: 'Rowlf',
        title: 'Marketing Strategist',
        emoji: '🎯',
        deskX: 560, deskY: 120,
        color: '#8B5CF6',
        bodyColor: '#1E293B',
        hairColor: '#5C4033',
        skinColor: '#F5D0B8',
        legColor: '#1E293B',
        status: 'thinking',
        task: 'Planning campaign',
        sprite: this.makeSprite([
          '..HHH...',
          '.HHHHH..',
          'HSSSSSH.',
          'SWW SWW.',
          '.S.S.S..',
          'SSBBBBSS',
          'SSBBBBSS',
          'SSBBBSS.',
          '.SBBBS..',
          '.S.B.S..',
          '.LL.LL..',
          '........',
        ], { H: '#5C4033', S: '#1E293B', W: '#F5D0B8', B: '#334155', L: '#1E293B' })
      },
      {
        id: 'piggy',
        name: 'Piggy',
        title: 'Content Writer',
        emoji: '✍️',
        deskX: 120, deskY: 340,
        color: '#EC4899',
        bodyColor: '#F472B6',
        hairColor: '#E8A040',
        skinColor: '#FFE0CC',
        legColor: '#A855F7',
        status: 'working',
        task: 'Writing blog post',
        sprite: this.makeSprite([
          '..HHH...',
          '.HHHHH..',
          'HSSSSSH.',
          'SWW SWW.',
          '.SSSSS..',
          'PPPPPPP.',
          'SPSPSPS.',
          'SPPPPS..',
          '.PPPS...',
          '.PSPS...',
          'L.L.L.L.',
          '..L.L...',
        ], { H: '#E8A040', S: '#F472B6', W: '#FFE0CC', P: '#EC4899', L: '#A855F7' })
      },
      {
        id: 'scooter',
        name: 'Scooter',
        title: 'Research Agent',
        emoji: '🔍',
        deskX: 340, deskY: 370,
        color: '#10B981',
        bodyColor: '#34D399',
        hairColor: '#92400E',
        skinColor: '#FDE8C8',
        legColor: '#065F46',
        status: 'idle',
        task: 'Ready for next task',
        sprite: this.makeSprite([
          '..HHH...',
          '.HHHHH..',
          'HSSSSSH.',
          'SWW SWW.',
          '.SSSSS..',
          'SSSSSSSS',
          'SSSSSSSS',
          'SSSSSS..',
          '.SSSS...',
          '.S..S...',
          'L.L.L.L.',
          '..L.L...',
        ], { H: '#92400E', S: '#34D399', W: '#FDE8C8', L: '#065F46' })
      },
      {
        id: 'rawlf',
        name: 'Rawlf',
        title: 'Operations',
        emoji: '⚙️',
        deskX: 560, deskY: 390,
        color: '#F59E0B',
        bodyColor: '#FBBF24',
        hairColor: '#78350F',
        skinColor: '#FDE0C0',
        legColor: '#92400E',
        status: 'working',
        task: 'Processing queue',
        sprite: this.makeSprite([
          '..HHH...',
          '.HHHHH..',
          'HSSSSSH.',
          'SWW SWW.',
          '.S.S.S..',
          'SSSSSSSS',
          'SSSSSSSS',
          'SSSSS...',
          '.SSSS...',
          '.S..S...',
          'L.L.L.L.',
          '..L.L...',
        ], { H: '#78350F', S: '#FBBF24', W: '#FDE0C0', L: '#92400E' })
      },
      {
        id: 'sam',
        name: 'Sam',
        title: 'Monitor',
        emoji: '📡',
        deskX: 780, deskY: 80,
        color: '#6366F1',
        bodyColor: '#4F46E5',
        hairColor: '#1E1B4B',
        skinColor: '#FDE8C8',
        legColor: '#3730A3',
        status: 'working',
        task: 'Checking system health',
        sprite: this.makeSprite([
          '..HHH...',
          '.HHHHH..',
          'HSSSSSH.',
          'SWW SWW.',
          '.S.S.S..',
          'SSBBBBSS',
          'SSBBBBSS',
          'SSBBBS..',
          '.SBBBS..',
          '.S.B.S..',
          'LL.L.LL.',
          '..L.L...',
        ], { H: '#1E1B4B', S: '#4F46E5', W: '#FDE8C8', B: '#4338CA', L: '#3730A3' })
      }
    ];
  }

  makeSprite(rows, colors) {
    return rows.map(row => {
      return [...row].map(ch => colors[ch] || null);
    });
  }

  generateFloor() {
    this.floorTiles = [];
    const tileW = 24;
    const tileH = 24;
    for (let y = 0; y < 540; y += tileH) {
      for (let x = 0; x < 960; x += tileW) {
        const dark = ((x / tileW) + (y / tileH)) % 2 === 0;
        this.floorTiles.push({ x, y, w: tileW, h: tileH, dark });
      }
    }
  }

  startLoop() {
    const loop = () => {
      this.frame++;
      this.render();
      if (this.frame % 60 === 0) this.simulateActivity();
      this.animId = requestAnimationFrame(loop);
    };
    loop();
  }

  simulateActivity() {
    // Randomly toggle agent status for life-like feel
    this.agents.forEach(a => {
      if (Math.random() < 0.06) {
        const roll = Math.random();
        a.status = roll < 0.6 ? 'working' : (roll < 0.85 ? 'thinking' : 'away');
      }
      // update task text based on status
      if (a.status === 'working') {
        if (a.id === 'beaker') a.task = 'Coordinating operations';
        if (a.id === 'walter') a.task = this.pickTask(['Building SPA', 'Debugging API', 'Writing tests', 'Refactoring code']);
        if (a.id === 'piggy') a.task = this.pickTask(['Writing blog post', 'Editing copy', 'Researching topic', 'Reviewing draft']);
        if (a.id === 'scooter') a.task = this.pickTask(['Analyzing data', 'Searching trends', 'Compiling report']);
        if (a.id === 'rowlf') a.task = this.pickTask(['Planning campaign', 'Reviewing metrics', 'Drafting strategy']);
        if (a.id === 'rawlf') a.task = this.pickTask(['Optimizing flows', 'Checking logs', 'Processing queue']);
        if (a.id === 'sam') a.task = this.pickTask(['Checking health', 'Monitoring services', 'Scanning logs', 'Verifying uptime']);
      } else if (a.status === 'thinking') {
        a.task = this.pickTask(['Thinking...', 'Considering options', 'Evaluating data']);
      } else {
        a.task = 'Away';
      }
    });
  }

  pickTask(tasks) {
    return tasks[Math.floor(Math.random() * tasks.length)];
  }

  render() {
    const ctx = this.ctx;
    const W = 960, H = 540;

    // --- Background wall ---
    ctx.fillStyle = '#1a1a2e';
    ctx.fillRect(0, 0, W, H);

    // --- Floor ---
    this.floorTiles.forEach(t => {
      ctx.fillStyle = t.dark ? '#1e1e32' : '#22223a';
      ctx.fillRect(t.x, t.y, t.w, t.h);
    });
    // Floor line
    ctx.strokeStyle = '#2a2a44';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, 60);
    ctx.lineTo(W, 60);
    ctx.stroke();

    // --- Wall paneling ---
    ctx.fillStyle = '#16162a';
    ctx.fillRect(0, 0, W, 60);

    // --- Windows ---
    const windows = [
      { x: 60, y: 8 }, { x: 200, y: 8 },
      { x: 420, y: 8 }, { x: 560, y: 8 },
      { x: 700, y: 8 }, { x: 840, y: 8 }
    ];
    windows.forEach(w => {
      // Night sky
      ctx.fillStyle = '#0f1245';
      ctx.fillRect(w.x, w.y, 80, 44);
      // Stars
      ctx.fillStyle = '#ffffff';
      for (let i = 0; i < 6; i++) {
        const sx = w.x + 8 + ((this.frame * 0.1 + i * 37) % 64);
        const sy = w.y + 6 + ((i * 23) % 32);
        ctx.fillRect(sx, sy, 2, 2);
      }
      // Window frame
      ctx.strokeStyle = '#2a2a44';
      ctx.lineWidth = 2;
      ctx.strokeRect(w.x, w.y, 80, 44);
      ctx.beginPath();
      ctx.moveTo(w.x + 40, w.y);
      ctx.lineTo(w.x + 40, w.y + 44);
      ctx.stroke();
    });

    // --- Clock on wall ---
    this.drawClock(460, 14);

    // --- Agents & desks ---
    this.agents.forEach(a => this.drawAgent(a));

    // --- Legend / Status bar at bottom ---
    ctx.fillStyle = '#0d0d18';
    ctx.fillRect(0, H - 40, W, 40);
    ctx.strokeStyle = '#1f1f30';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, H - 40);
    ctx.lineTo(W, H - 40);
    ctx.stroke();

    let lx = 20;
    ctx.font = '11px Inter, sans-serif';
    this.agents.forEach((a, i) => {
      // Status dot
      ctx.fillStyle = a.status === 'working' ? '#22c55e' : a.status === 'thinking' ? '#f59e0b' : '#6b7280';
      ctx.beginPath();
      ctx.arc(lx, H - 20, 4, 0, Math.PI * 2);
      ctx.fill();

      // Name
      ctx.fillStyle = '#e4e4e7';
      ctx.font = '12px Inter, sans-serif';
      ctx.fillText(`${a.emoji} ${a.name}`, lx + 10, H - 17);

      lx += ctx.measureText(`${a.emoji} ${a.name}`).width + 30;

      // Task text
      if (i === this.agents.length - 1) {
        const active = this.agents.filter(x => x.status === 'working').length;
        ctx.fillStyle = '#8f8f9a';
        ctx.font = '11px Inter, sans-serif';
        ctx.fillText(`— ${active} active · ${this.agents.length} agents`, lx, H - 17);
      }
    });
  }

  drawClock(x, y) {
    const ctx = this.ctx;
    const r = 18;
    ctx.fillStyle = '#0d0d18';
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#3a3a55';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.stroke();

    // Hour hand
    const hAngle = ((this.frame * 0.01) % 360) * Math.PI / 180;
    ctx.strokeStyle = '#EE6C14';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + Math.cos(hAngle - Math.PI/2) * 10, y + Math.sin(hAngle - Math.PI/2) * 10);
    ctx.stroke();

    // Minute hand
    const mAngle = ((this.frame * 0.1) % 360) * Math.PI / 180;
    ctx.strokeStyle = '#e4e4e7';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + Math.cos(mAngle - Math.PI/2) * 14, y + Math.sin(mAngle - Math.PI/2) * 14);
    ctx.stroke();
  }

  drawAgent(agent) {
    const ctx = this.ctx;
    const dx = agent.deskX;
    const dy = agent.deskY;
    const P = this.P;
    const sprite = agent.sprite;

    // --- Desk ---
    const deskW = 72;
    const deskH = 28;
    const deskTop = deskH * 0.35;
    const deskLegW = 4;

    // Desk legs
    ctx.fillStyle = '#4a4a5a';
    ctx.fillRect(dx + 6, dy + deskTop + 18, deskLegW, 10);
    ctx.fillRect(dx + deskW - 10, dy + deskTop + 18, deskLegW, 10);

    // Desk top surface (wood)
    ctx.fillStyle = '#5c3a1e';
    ctx.fillRect(dx, dy + deskTop, deskW, 4);
    ctx.fillStyle = '#6b4423';
    ctx.fillRect(dx, dy + deskTop + 4, deskW, 3);
    // Desk front
    ctx.fillStyle = '#4a2e15';
    ctx.fillRect(dx, dy + deskTop + 7, deskW, 11);

    // Drawer line
    ctx.strokeStyle = '#3a2210';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(dx + 8, dy + deskTop + 11);
    ctx.lineTo(dx + deskW - 8, dy + deskTop + 11);
    ctx.stroke();

    // --- Monitor ---
    const monW = 28;
    const monH = 20;
    const monX = dx + (deskW - monW) / 2;
    const monY = dy + deskTop - monH + 2;

    // Monitor stand
    ctx.fillStyle = '#333';
    ctx.fillRect(dx + deskW/2 - 3, dy + deskTop - 2, 6, 4);

    // Monitor bezel
    ctx.fillStyle = '#222';
    ctx.fillRect(monX - 1, monY - 1, monW + 2, monH + 2);

    // Monitor screen
    const isWorking = agent.status === 'working';
    const screenContent = this.frame % 40 < 20;
    if (isWorking && screenContent) {
      // Code on screen (green terminal)
      ctx.fillStyle = '#003300';
      ctx.fillRect(monX, monY, monW, monH);
      for (let i = 0; i < 3; i++) {
        ctx.fillStyle = i % 2 === 0 ? '#00ff00' : '#00cc00';
        const lineY = monY + 4 + i * 5;
        ctx.fillRect(monX + 3, lineY, 6 + (this.frame % 14), 2);
      }
      // Cursor blinking
      if (this.frame % 20 < 10) {
        ctx.fillStyle = '#00ff00';
        ctx.fillRect(monX + 3 + (this.frame % 18), monY + 4 + (this.frame % 3) * 5, 2, 2);
      }
    } else if (agent.status === 'thinking' && screenContent) {
      // Blue thinking screen
      ctx.fillStyle = '#001a33';
      ctx.fillRect(monX, monY, monW, monH);
      ctx.fillStyle = '#4499ff';
      ctx.font = '8px sans-serif';
      ctx.fillText('?', monX + 10, monY + 12);
    } else if (agent.status === 'away') {
      ctx.fillStyle = '#1a1a2a';
      ctx.fillRect(monX, monY, monW, monH);
      // Screen saver
      ctx.fillStyle = '#333';
      ctx.fillRect(monX + 4, monY + 4, 2, 2);
      ctx.fillRect(monX + 10, monY + 8, 2, 2);
      ctx.fillRect(monX + 16, monY + 4, 2, 2);
    } else {
      ctx.fillStyle = '#0a0a18';
      ctx.fillRect(monX, monY, monW, monH);
      // Dim standby light
      ctx.fillStyle = '#222233';
      ctx.fillRect(monX + 12, monY + 9, 4, 2);
    }

    // --- Pixel character ---
    const charX = dx + deskW / 2 - (8 * P) / 2;
    const charY = dy - 8 * P + 2;

    // Draw sprite pixels
    for (let row = 0; row < sprite.length; row++) {
      for (let col = 0; col < sprite[row].length; col++) {
        const color = sprite[row][col];
        if (!color) continue;

        let px = charX + col * P;
        let py = charY + row * P;

        // Animation: slight bob when working
        if (agent.status === 'working' && row >= 8) {
          py += Math.sin(this.frame * 0.1 + agent.deskX) * 0.5;
        }
        // Animation: thinking head tilt
        if (agent.status === 'thinking' && row < 4) {
          px += Math.sin(this.frame * 0.05) * 0.5;
        }

        ctx.fillStyle = color;
        ctx.fillRect(Math.round(px), Math.round(py), P, P);
      }
    }

    // --- Speech bubble / task indicator ---
    if (agent.status !== 'away') {
      const bubbleY = dy - 8 * P - 16;
      const bubbleX = dx + deskW / 2;

      // Small status indicator
      ctx.fillStyle = agent.status === 'working' ? '#22c55e' : '#f59e0b';
      ctx.beginPath();
      ctx.arc(bubbleX - 26, bubbleY + 4, 3, 0, Math.PI * 2);
      ctx.fill();

      // Task text (scrolls)
      ctx.fillStyle = '#9ca3af';
      ctx.font = '10px Inter, sans-serif';
      const txt = agent.status === 'working' ? agent.task : (agent.status === 'thinking' ? '🤔 ' + agent.task : '');
      if (txt) {
        ctx.fillText(txt, bubbleX - 18, bubbleY + 5);
      }
    }

    // --- Name plate ---
    ctx.fillStyle = '#2a2a40';
    ctx.fillRect(dx, dy + deskTop + 20, deskW, 16);
    ctx.fillStyle = '#e4e4e7';
    ctx.font = '9px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(`${agent.emoji} ${agent.name}`, dx + deskW / 2, dy + deskTop + 31);
    ctx.textAlign = 'start';

    // --- Desk light ---
    if (agent.status === 'working') {
      const glow = Math.sin(this.frame * 0.05) * 0.15 + 0.2;
      ctx.fillStyle = `rgba(238, 108, 20, ${glow})`;
      ctx.fillRect(dx - 8, dy - 20, deskW + 16, deskTop + 40);
    }
  }

  destroy() {
    if (this.animId) cancelAnimationFrame(this.animId);
    this.container.innerHTML = '';
  }
}

// Global for app.js to call
let _officeInstance = null;

function renderOffice(containerEl) {
  if (_officeInstance) _officeInstance.destroy();
  _officeInstance = new PixelOffice(containerEl);
}

// Expose for inline header action
window._renderOffice = renderOffice;