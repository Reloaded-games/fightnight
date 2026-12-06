// The in-game HUD: drawn with Canvas2D every frame from the JSON snapshot the game produces.
import { RARITY, RARITY_DARK, AMMO_NAMES, MAT_COLORS, MAT_NAMES, PIECE_NAMES, drawItem, drawWeapon, drawAmmo, drawMaterial, drawPiece, drawSkull, drawPerson, drawStorm, drawSteps, drawShot } from './icons.js';

const FONT = '"Burbank Big Condensed","Bebas Neue","Oswald","Impact","Haettenschweiler","Arial Narrow Bold","Arial Narrow",system-ui,sans-serif';
const WORLD = 1920; // matches fn_core::world::WORLD_SIZE
const STORM_PHASES = 7; // matches PHASES in matchflow.rs

// What each hotbar slot is, written under its icon (same order as WeaponKind::ALL / ConsumableKind::ALL in the game).
const WEAPON_LABELS = ['PISTOL', 'SUBMACHINE', 'RIFLE', 'SHOTGUN', 'SNIPER', 'ROCKET'];
const CONSUMABLE_LABELS = ['BANDAGE', 'MEDKIT', 'MINI SHIELD', 'BIG SHIELD', 'CHUG JUG', 'SLURP'];
const UTILITY_LABELS = ['FRAG', 'IMPULSE', 'BOOGIE', 'LAUNCH PAD']; // UtilityKind::ALL
export function slotLabel(slot) {
  if (!slot) return '';
  if (slot.t === 'p') return 'PICKAXE';
  if (slot.t === 'w') return WEAPON_LABELS[slot.k] || String(slot.n || '').toUpperCase();
  if (slot.t === 'u') return UTILITY_LABELS[slot.k] || String(slot.n || '').toUpperCase();
  return CONSUMABLE_LABELS[slot.k] || String(slot.n || '').toUpperCase();
}
const stacks = (slot) => slot && (slot.t === 'c' || slot.t === 'u');

function fmtTime(s) {
  s = Math.max(0, Math.ceil(s));
  return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
}

/** The supply drop marker: a blue crate with a white cross, under a little parachute while it is still coming down. */
function drawSupply(ctx, x, y, r, air, S) {
  ctx.save();
  if (air) {
    ctx.fillStyle = '#f4f8ff'; ctx.strokeStyle = '#0b1030'; ctx.lineWidth = 1.5 * S;
    ctx.beginPath(); ctx.arc(x, y - r * 1.15, r * 1.15, Math.PI, 0); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(x - r * 1.1, y - r * 1.15); ctx.lineTo(x - r * 0.6, y - r * 0.5); ctx.moveTo(x + r * 1.1, y - r * 1.15); ctx.lineTo(x + r * 0.6, y - r * 0.5); ctx.stroke();
  }
  ctx.fillStyle = '#2f7bff'; ctx.strokeStyle = '#fff'; ctx.lineWidth = 2 * S;
  ctx.fillRect(x - r, y - r * 0.8, r * 2, r * 1.6); ctx.strokeRect(x - r, y - r * 0.8, r * 2, r * 1.6);
  ctx.fillStyle = '#fff';
  ctx.fillRect(x - r * 0.16, y - r * 0.55, r * 0.32, r * 1.1); ctx.fillRect(x - r * 0.55, y - r * 0.16, r * 1.1, r * 0.32);
  ctx.restore();
}

export class Hud {
  constructor(canvas, mapImage) {
    this.c = canvas;
    this.ctx = canvas.getContext('2d');
    this.map = mapImage; // canvas holding the 1024x1024 island map
    this.W = 1; this.H = 1; this.dpr = 1;
    this.notices = []; // pickup notifications
    this.prev = null;
    this.matFlash = [0, 0, 0];
    this.slotFlash = [0, 0, 0, 0, 0, 0];
    this.hitT = 0;
    this.time = 0;
    this.fps = 60;
    this.showPerf = false;
    this.showSounds = true; // markers around the crosshair for the footsteps and shots the player hears
    this.perf = '';
    this.spectateHint = 0;
    this.banners = []; // "ELIMINATED name" popups for the player's own kills
    this.seenFeed = new Set();
    this.gap = null; // the crosshair's opening, eased towards the weapon's spread
    this.dt = 0.016;
  }

  /** Forget everything tied to the previous match (pickup notices, banners, change detection). */
  reset() {
    this.notices = []; this.prev = null; this.banners = []; this.seenFeed.clear();
    this.matFlash = [0, 0, 0]; this.slotFlash = [0, 0, 0, 0, 0, 0];
  }

  resize(w, h, dpr) {
    this.dpr = dpr; this.W = w; this.H = h;
    this.c.width = Math.floor(w * dpr); this.c.height = Math.floor(h * dpr);
  }

  clear() {
    this.ctx.setTransform(1, 0, 0, 1, 0, 0);
    this.ctx.clearRect(0, 0, this.c.width, this.c.height);
  }

  // ---- helpers ----------------------------------------------------------------------------------------
  text(str, x, y, size, color = '#fff', align = 'left', opts = {}) {
    const ctx = this.ctx;
    ctx.save();
    ctx.font = `${opts.weight || 900} ${opts.italic === false ? '' : 'italic '}${size}px ${FONT}`;
    ctx.textAlign = align; ctx.textBaseline = opts.base || 'alphabetic';
    const mw = opts.maxWidth || undefined; // long labels are squeezed to fit instead of overflowing
    if (opts.shadow !== false) { ctx.lineWidth = Math.max(2, size * 0.14); ctx.strokeStyle = opts.stroke || 'rgba(8,12,40,.85)'; ctx.lineJoin = 'round'; ctx.strokeText(str, x, y, mw); }
    ctx.fillStyle = color; ctx.fillText(str, x, y, mw);
    ctx.restore();
  }

  skew(x, y, w, h, fill, k = -0.3, stroke) {
    const ctx = this.ctx;
    ctx.save();
    ctx.transform(1, 0, k, 1, -k * (y + h / 2), 0);
    ctx.fillStyle = fill; ctx.fillRect(x, y, w, h);
    if (stroke) { ctx.lineWidth = 2; ctx.strokeStyle = stroke; ctx.strokeRect(x, y, w, h); }
    ctx.restore();
  }

  // ---- main entry ------------------------------------------------------------------------------------------
  draw(s, dt) {
    this.time += dt;
    this.dt = dt;
    const ctx = this.ctx;
    this.clear();
    if (!s) return;
    ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    const W = this.W, H = this.H;
    const S = Math.max(0.62, Math.min(1.5, H / 1080));
    this.S = S;
    this.track(s, dt);
    const dead = s.dead;

    this.damageIndicators(s, W, H, S);
    if (!dead) this.shieldFlash(s, W, H, S);
    if (!dead || s.spec) {
      this.compass(s, W, S);
      this.minimap(s, W, S);
      this.stormInfo(s, W, S);
      this.feed(s, W, S);
      this.toasts(s, W, S);
    }
    if (!dead) {
      this.vitals(s, W, H, S);
      this.hotbar(s, W, H, S);
      this.ammo(s, W, H, S);
      this.crosshair(s, W, H, S);
      this.prompt(s, W, H, S);
      this.heal(s, W, H, S);
      this.boogie(s, W, H, S);
      this.busPrompts(s, W, H, S);
      this.notice(s, W, H, S);
      this.bannersDraw(s, W, H, S);
    } else {
      this.spectating(s, W, H, S);
    }
    if (!dead || s.spec) {
      this.soundIndicators(s, W, H, S); // after the crosshair, so they stay visible through a sniper scope
      this.nameTags(s, W, H, S);
    }
    this.damageNumbers(s, W, H, S);
    if (this.showPerf) this.text(this.perf, 12, H - 14, 15 * S, '#9dffb0', 'left', { italic: false, weight: 600 });
    if (s.net) this.netInfo(s.net, W, H, S);
  }

  // Multiplayer: who is playing and how good the connection is, small, in the bottom right.
  netInfo(n, W, H, S) {
    const ping = n.role === 'guest' ? `${n.ping} ms` : 'host';
    const col = n.role === 'guest' ? (n.ping < 70 ? '#9dffb0' : n.ping < 150 ? '#ffe08a' : '#ff8f9a') : '#9dffb0';
    this.text(`${n.players} players  \u00b7  ${ping}`, W - 12, H - 8, 13 * S, col, 'right', { italic: false, weight: 600 });
  }

  // Detect pickups / changes between frames for the notification list.
  track(s, dt) {
    const p = this.prev;
    if (p && !s.dead && p.ph === s.ph) {
      for (let i = 0; i < 6; i++) {
        const a = p.slots[i], b = s.slots[i];
        if (b && (!a || a.t !== b.t || a.k !== b.k || a.r !== b.r || (stacks(b) && b.c > a.c))) {
          this.notices.push({ txt: stacks(b) ? `${b.n} x${b.c}` : b.n, r: b.r ?? 0, age: 0 });
          this.slotFlash[i] = 1;
        }
      }
      for (let i = 0; i < 3; i++) if (s.mats[i] > p.mats[i]) { this.matFlash[i] = 1; this.notices.push({ txt: `+${s.mats[i] - p.mats[i]} ${MAT_NAMES[i]}`, r: -1, age: 0, mat: i }); }
      for (let i = 0; i < 5; i++) if (s.ammo[i] > p.ammo[i] + 0) this.notices.push({ txt: `+${s.ammo[i] - p.ammo[i]} ${AMMO_NAMES[i]} ammo`, r: -2, age: 0, ammo: i });
    }
    // the player's own eliminations get a big centre-screen banner
    for (const f of s.feed) {
      const key = f.v + '|' + f.k + '|' + Math.floor((s.t - f.age) * 2);
      if (f.me && !this.seenFeed.has(key) && f.age < 1.5) { this.seenFeed.add(key); this.banners.push({ name: f.v, age: 0, kills: s.kills }); }
    }
    if (this.seenFeed.size > 64) this.seenFeed.clear();
    for (const b of this.banners) b.age += dt;
    this.banners = this.banners.filter((b) => b.age < 2.8).slice(-2);
    this.prev = s;
    for (const n of this.notices) n.age += dt;
    this.notices = this.notices.filter((n) => n.age < 3.2).slice(-6);
    for (let i = 0; i < 3; i++) this.matFlash[i] = Math.max(0, this.matFlash[i] - dt * 2.5);
    for (let i = 0; i < 6; i++) this.slotFlash[i] = Math.max(0, this.slotFlash[i] - dt * 2.5);
    this.hitT = s.hit.t;
  }

  // ---- vitals ---------------------------------------------------------------------------------------------
  vitals(s, W, H, S) {
    const ctx = this.ctx;
    const bw = 330 * S, bh = 22 * S, x = 36 * S, y = H - 52 * S;
    const bar = (yy, val, max, col, col2, label) => {
      this.skew(x - 3, yy - 3, bw + 6, bh + 6, 'rgba(6,10,36,.8)');
      ctx.save();
      ctx.transform(1, 0, -0.3, 1, 0.3 * (yy + bh / 2), 0);
      const g = ctx.createLinearGradient(0, yy, 0, yy + bh);
      g.addColorStop(0, col2); g.addColorStop(1, col);
      ctx.fillStyle = g; ctx.fillRect(x, yy, bw * Math.max(0, Math.min(1, val / max)), bh);
      ctx.fillStyle = 'rgba(255,255,255,.22)'; ctx.fillRect(x, yy, bw * Math.max(0, Math.min(1, val / max)), bh * 0.35);
      ctx.fillStyle = 'rgba(6,10,36,.55)';
      for (let i = 1; i < 4; i++) ctx.fillRect(x + (bw * i) / 4 - 1, yy, 2, bh);
      ctx.restore();
      this.text(String(Math.ceil(val)), x + bw + 12 * S, yy + bh - 1 * S, 26 * S, '#fff');
    };
    const lowHp = s.hp < 30;
    bar(y - 30 * S, s.sh, 100, '#2f8cff', '#6fc4ff', 'shield');
    bar(y, s.hp, 100, lowHp ? '#ff4a4a' : '#5fd13a', lowHp ? '#ff9a8a' : '#a7f07a', 'health');
    // heart / shield glyphs
    this.text('+', x - 24 * S, y + bh - 2 * S, 28 * S, '#7dff5c');
    this.text('◆', x - 26 * S, y - 30 * S + bh - 1 * S, 22 * S, '#69bcff');
    // Slurp Juice still working: a pulsing tag over the bars
    if (s.regen) {
      const k = 0.6 + 0.4 * Math.sin(this.time * 6);
      this.text('▲ SLURPING', x, y - 40 * S, 17 * S, `rgba(120,230,255,${k})`, 'left');
    }
  }

  // The player's shield just shattered: the edges of the screen flash blue and the bars say so.
  shieldFlash(s, W, H, S) {
    if (!(s.shb > 0)) return;
    const ctx = this.ctx;
    const k = Math.min(1, s.shb);
    ctx.save();
    const g = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.32, W / 2, H / 2, Math.hypot(W, H) * 0.56);
    g.addColorStop(0, 'rgba(70,160,255,0)');
    g.addColorStop(1, `rgba(70,160,255,${0.55 * k * k})`);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.restore();
    if (k > 0.25) this.text('SHIELD BROKEN', 36 * S, H - 122 * S - (1 - k) * 10 * S, 20 * S, `rgba(140,205,255,${Math.min(1, (k - 0.25) * 3)})`, 'left');
  }

  // A Boogie Bomb got you: you can't stop dancing for a few seconds.
  boogie(s, W, H, S) {
    if (!(s.boogie > 0)) return;
    const hue = (this.time * 220) % 360;
    this.text('BOOGIE BOMB!', W / 2, H * 0.3, 44 * S, `hsl(${hue},95%,68%)`, 'center');
    this.text(`You can't stop dancing · ${s.boogie.toFixed(1)}s`, W / 2, H * 0.3 + 32 * S, 20 * S, '#f3e6ff', 'center');
  }

  // ---- hotbar -------------------------------------------------------------------------------------------------
  hotbar(s, W, H, S) {
    const ctx = this.ctx;
    const sz = 68 * S, gap = 7 * S;
    const total = 6 * sz + 5 * gap;
    const x0 = W / 2 - total / 2 - 10 * S;
    const y0 = H - sz - 22 * S;
    for (let i = 0; i < 6; i++) {
      const sel = s.sel === i && !s.build.on;
      const slot = s.slots[i];
      const grow = sel ? 1.18 : 1 + this.slotFlash[i] * 0.12;
      const w = sz * grow, h = sz * grow;
      const x = x0 + i * (sz + gap) - (w - sz) / 2, y = y0 - (h - sz) + (sel ? 0 : 0);
      ctx.save();
      const rar = slot && slot.r != null ? slot.r : slot && slot.t === 'p' ? 0 : -1;
      const base = rar >= 0 ? RARITY[rar] : '#5a6490';
      // body
      const g = ctx.createLinearGradient(0, y, 0, y + h);
      g.addColorStop(0, slot ? (rar >= 0 ? this.alpha(base, 0.5) : 'rgba(60,70,120,.55)') : 'rgba(10,16,50,.55)');
      g.addColorStop(1, slot ? this.alpha(RARITY_DARK[Math.max(0, rar)], 0.9) : 'rgba(10,16,50,.75)');
      ctx.fillStyle = g; ctx.fillRect(x, y, w, h);
      if (slot) { ctx.fillStyle = base; ctx.fillRect(x, y + h - 5 * S, w, 5 * S); }
      ctx.lineWidth = sel ? 3.5 * S : 2 * S; ctx.strokeStyle = sel ? '#fff' : 'rgba(255,255,255,.35)'; ctx.strokeRect(x, y, w, h);
      if (sel) { ctx.shadowColor = base; ctx.shadowBlur = 18 * S; ctx.strokeRect(x, y, w, h); }
      ctx.restore();
      if (slot) {
        drawItem(ctx, slot, x + 5 * S, y + 8 * S, w - 10 * S, h - 30 * S);
        // what it is, in words
        this.text(slotLabel(slot), x + w / 2, y + h - 9 * S, 12.5 * S, sel ? '#fff' : 'rgba(235,242,255,.92)', 'center', { maxWidth: w - 8 * S, weight: 800 });
      }
      this.text(String(i + 1), x + 6 * S, y + 17 * S, 17 * S, 'rgba(255,255,255,.85)');
      if (slot && slot.t === 'w') this.text(String(slot.a), x + w - 6 * S, y + 18 * S, 17 * S, slot.a === 0 ? '#ff7d7d' : '#fff', 'right');
      if (stacks(slot)) this.text(String(slot.c), x + w - 6 * S, y + 18 * S, 19 * S, '#fff', 'right');
    }
    // materials
    if (s.gameMode === 'zero-build') return;
    const mx = x0 + total + 26 * S;
    for (let i = 0; i < 3; i++) {
      const act = s.build.on && s.build.mat === i;
      const mw = 80 * S, mh = 21 * S, my = y0 + 1 * S + i * (mh + 2 * S);
      this.skew(mx, my, mw, mh, act ? 'rgba(255,255,255,.95)' : 'rgba(8,12,44,.62)', -0.25, act ? '#fff' : 'rgba(255,255,255,.25)');
      ctx.save(); ctx.globalAlpha = 1; drawMaterial(ctx, i, mx + 6 * S, my + 1 * S, 19 * S, 19 * S); ctx.restore();
      const flash = this.matFlash[i];
      this.text(String(s.mats[i]), mx + mw - 10 * S, my + mh - 4 * S, 17 * S + flash * 5, act ? '#10163d' : (flash > 0 ? '#fff29a' : '#fff'), 'right', { stroke: act ? 'rgba(255,255,255,0)' : undefined, shadow: !act });
    }
  }

  alpha(hex, a) {
    const n = parseInt(hex.slice(1), 16);
    return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
  }

  // ---- ammo / building pieces ------------------------------------------------------------------------------------
  ammo(s, W, H, S) {
    const x = W - 40 * S, y = H - 60 * S;
    if (s.vehicle) {
      this.text((s.vehicle.name || 'Island Buggy').toUpperCase(), x, y - 54 * S, 26 * S, '#ffe94a', 'right');
      this.text(`${Math.round(Math.abs(s.vehicle.speed))} km/h`, x, y + 4 * S, 52 * S, '#fff', 'right');
      this.text('WASD drive · Shift boost · Space brake · E exit', x, y + 32 * S, 18 * S, '#d2eaff', 'right');
      return;
    }
    if (s.build.on) {
      // piece picker
      const keys = ['Z', 'X', 'C', 'V'];
      const sz = 70 * S, gap = 8 * S;
      const x0 = W - 40 * S - 4 * sz - 3 * gap;
      for (let i = 0; i < 4; i++) {
        const sel = s.build.piece === i;
        const px = x0 + i * (sz + gap), py = H - sz - 30 * S;
        const ctx = this.ctx;
        ctx.save();
        ctx.fillStyle = sel ? 'rgba(255,255,255,.95)' : 'rgba(8,12,44,.7)'; ctx.fillRect(px, py, sz, sz);
        ctx.strokeStyle = sel ? MAT_COLORS[s.build.mat] : 'rgba(255,255,255,.3)'; ctx.lineWidth = sel ? 4 * S : 2 * S; ctx.strokeRect(px, py, sz, sz);
        ctx.restore();
        drawPiece(ctx, i, px + 4 * S, py + 4 * S, sz - 8 * S, sz - 14 * S, sel ? '#10163d' : '#e8f0ff');
        this.text(keys[i], px + 6 * S, py + 18 * S, 16 * S, sel ? '#10163d' : '#fff', 'left', { shadow: !sel });
        this.text(PIECE_NAMES[i], px + sz / 2, py + sz - 5 * S, 14 * S, sel ? '#10163d' : '#cfe0ff', 'center', { shadow: !sel });
      }
      const enough = s.mats[s.build.mat] >= s.build.cost;
      this.text(enough ? `${MAT_NAMES[s.build.mat]} ${s.build.cost}` : `Not enough ${MAT_NAMES[s.build.mat]}`, x, H - sz - 40 * S, 22 * S, enough ? MAT_COLORS[s.build.mat] : '#ff7d7d', 'right');
      return;
    }
    const w = s.wep;
    const held = s.slots[s.sel];
    if (!w && held && held.t === 'u') {
      // a grenade or a trap in hand: its name, how many, and what the mouse does
      this.text(held.n, x, y - 54 * S, 22 * S, '#fff', 'right');
      this.ctx.fillStyle = RARITY[held.r]; this.ctx.fillRect(x - 200 * S, y - 48 * S, 200 * S, 4 * S);
      this.text(String(held.c), x - 112 * S, y + 14 * S, 74 * S, '#fff', 'right');
      this.text(held.throw ? 'Click to throw' : 'Click to place', x - 100 * S, y + 4 * S, 22 * S, 'rgba(255,255,255,.85)', 'left');
      return;
    }
    if (!w) return;
    const ctx = this.ctx;
    // weapon name + rarity underline
    this.text(w.n, x, y - 54 * S, 22 * S, '#fff', 'right');
    ctx.fillStyle = RARITY[w.r]; ctx.fillRect(x - 200 * S, y - 48 * S, 200 * S, 4 * S);
    drawWeapon(ctx, w.k, x - 330 * S, y - 66 * S, 120 * S, 60 * S, RARITY[w.r]);
    // ammo counts
    const mag = String(w.mag);
    this.text(mag, x - 112 * S, y + 14 * S, 74 * S, w.mag === 0 ? '#ff7d7d' : '#fff', 'right');
    this.text('| ' + w.res, x - 100 * S, y + 14 * S, 36 * S, 'rgba(255,255,255,.85)', 'left');
    drawAmmo(ctx, s.slots[s.sel] ? s.slots[s.sel].ak : 0, x - 38 * S, y - 28 * S, 36 * S, 36 * S);
  }

  // ---- crosshair ------------------------------------------------------------------------------------------------------
  crosshair(s, W, H, S) {
    if (s.vehicle) return;
    const ctx = this.ctx;
    const cx = W / 2, cy = H / 2;
    const w = s.wep;
    if (s.build.on || s.mode === 'bus' || s.mode === 'freefall' || s.mode === 'glide') {
      if (s.mode === 'glide' || s.mode === 'freefall') return;
    }
    // sniper scope overlay
    if (w && w.scope && s.ads && s.aim > 0.6) {
      const r = Math.min(W, H) * 0.46;
      ctx.save();
      ctx.fillStyle = `rgba(0,0,0,${Math.min(1, (s.aim - 0.6) * 2.5)})`;
      ctx.beginPath(); ctx.rect(0, 0, W, H); ctx.arc(cx, cy, r, 0, Math.PI * 2, true); ctx.fill('evenodd');
      ctx.strokeStyle = 'rgba(0,0,0,.95)'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(cx - r, cy); ctx.lineTo(cx + r, cy); ctx.moveTo(cx, cy - r); ctx.lineTo(cx, cy + r); ctx.stroke();
      ctx.strokeStyle = 'rgba(255,255,255,.25)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(cx, cy, r * 0.5, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
      return;
    }
    const ads = s.aim;
    // The crosshair opens to the cone the next shot will fall in: it grows with every shot of a burst, with running,
    // jumping and sliding, and closes again when the gun is held still or aimed. What it shows is what the gun does.
    const cone = w ? (w.spread || 0) * H / 2 : 0;
    const want = w ? Math.max((5 - 2 * ads) * S, cone) : 5 * S;
    this.gap = this.gap == null ? want : this.gap + (want - this.gap) * Math.min(1, this.dt * (want > this.gap ? 30 : 12));
    const gap = this.gap + (w ? 2.5 * S : 0);
    const len = (w ? 9 + 2 * (w.kick || 0) : 6) * S;
    const ring = w && w.pellets > 1; // a shotgun throws a pattern: its crosshair is the circle the pellets land in
    ctx.save();
    ctx.lineCap = 'butt';
    const draw = (col, lw) => {
      ctx.strokeStyle = col; ctx.lineWidth = lw;
      ctx.beginPath();
      if (w && !s.build.on) {
        if (ring) {
          for (let q = 0; q < 4; q++) {
            const a0 = q * Math.PI / 2 + 0.3, a1 = (q + 1) * Math.PI / 2 - 0.3;
            ctx.moveTo(cx + Math.cos(a0) * gap, cy + Math.sin(a0) * gap); ctx.arc(cx, cy, gap, a0, a1);
          }
        } else {
          ctx.moveTo(cx - gap - len, cy); ctx.lineTo(cx - gap, cy);
          ctx.moveTo(cx + gap, cy); ctx.lineTo(cx + gap + len, cy);
          ctx.moveTo(cx, cy - gap - len); ctx.lineTo(cx, cy - gap);
          ctx.moveTo(cx, cy + gap); ctx.lineTo(cx, cy + gap + len);
        }
      } else {
        ctx.moveTo(cx - 5 * S, cy); ctx.lineTo(cx + 5 * S, cy); ctx.moveTo(cx, cy - 5 * S); ctx.lineTo(cx, cy + 5 * S);
      }
      ctx.stroke();
    };
    draw('rgba(10,14,40,.85)', Math.max(4, 5 * S));
    draw('#fff', Math.max(2, 2.4 * S));
    ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(cx, cy, Math.max(1.6, 1.8 * S), 0, Math.PI * 2); ctx.fill();
    // reload ring
    if (w && w.reload > 0) {
      ctx.strokeStyle = 'rgba(8,12,40,.7)'; ctx.lineWidth = 8 * S; ctx.beginPath(); ctx.arc(cx, cy, 36 * S, 0, Math.PI * 2); ctx.stroke();
      ctx.strokeStyle = '#ffe94a'; ctx.lineWidth = 5 * S; ctx.beginPath(); ctx.arc(cx, cy, 36 * S, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * w.reload); ctx.stroke();
      this.text('RELOADING', cx, cy + 66 * S, 20 * S, '#ffe94a', 'center');
    } else if (w && w.mag === 0 && w.res === 0) {
      this.text('OUT OF AMMO', cx, cy + 66 * S, 20 * S, '#ff7d7d', 'center');
    } else if (w && w.mag === 0) {
      this.text('RELOAD  [R]', cx, cy + 66 * S, 20 * S, `rgba(255,233,74,${0.65 + 0.35 * Math.sin(this.time * 9)})`, 'center');
    } else if (w && w.magMax >= 4 && w.mag <= Math.ceil(w.magMax * 0.2)) {
      this.text('LOW AMMO', cx, cy + 66 * S, 17 * S, `rgba(255,190,90,${0.55 + 0.3 * Math.sin(this.time * 7)})`, 'center');
    }
    // somebody's shield just shattered under the player's fire: a blue ring bursts out of the crosshair
    if (s.shc > 0) {
      const k = 1 - Math.min(1, s.shc);
      ctx.globalAlpha = Math.min(1, s.shc * 1.4);
      ctx.strokeStyle = '#7fd0ff'; ctx.lineWidth = (4 - 2.5 * k) * S;
      ctx.beginPath(); ctx.arc(cx, cy, (16 + 34 * k) * S, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath();
      for (let q = 0; q < 6; q++) {
        const a = q * Math.PI / 3 + 0.5, r0 = (20 + 34 * k) * S, r1 = r0 + (10 - 6 * k) * S;
        ctx.moveTo(cx + Math.cos(a) * r0, cy + Math.sin(a) * r0); ctx.lineTo(cx + Math.cos(a) * r1, cy + Math.sin(a) * r1);
      }
      ctx.stroke();
      ctx.globalAlpha = 1;
      if (s.shc > 0.35) this.text('SHIELD CRACKED', cx, cy - 58 * S, 17 * S, `rgba(140,210,255,${Math.min(1, (s.shc - 0.35) * 3)})`, 'center');
    }
    // hit marker
    if (s.hit.t > 0) {
      const k = Math.min(1, s.hit.t / 0.22);
      const col = ['#ffffff', '#6cc4ff', '#ffd23a', '#ff3b3b'][s.hit.k] || '#fff';
      const g = (6 + (1 - k) * 8) * S, l = 11 * S;
      ctx.globalAlpha = Math.min(1, k * 1.6);
      ctx.strokeStyle = 'rgba(0,0,0,.6)'; ctx.lineWidth = 6 * S;
      const diag = () => { ctx.beginPath(); for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { ctx.moveTo(cx + sx * g, cy + sy * g); ctx.lineTo(cx + sx * (g + l), cy + sy * (g + l)); } ctx.stroke(); };
      diag(); ctx.strokeStyle = col; ctx.lineWidth = 3.4 * S; diag();
    }
    ctx.restore();
  }

  // ---- compass -----------------------------------------------------------------------------------------------------------
  compass(s, W, S) {
    const ctx = this.ctx;
    const heading = ((-s.yaw * 180 / Math.PI) % 360 + 360) % 360;
    const w = 420 * S, h = 30 * S, x = W / 2 - w / 2, y = 14 * S;
    ctx.save();
    ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    ctx.fillStyle = 'rgba(8,12,44,.45)'; ctx.fillRect(x, y, w, h);
    const ppd = w / 140; // pixels per degree
    for (let d = -90; d <= 90; d += 5) {
      const a = Math.round((heading + d) / 5) * 5;
      const off = (a - heading);
      let diff = ((off + 540) % 360) - 180;
      const px = W / 2 + diff * ppd;
      if (px < x || px > x + w) continue;
      const am = ((a % 360) + 360) % 360;
      const major = am % 45 === 0;
      const lab = { 0: 'N', 90: 'E', 180: 'S', 270: 'W', 45: 'NE', 135: 'SE', 225: 'SW', 315: 'NW' }[am];
      if (am % 15 === 0) {
        ctx.fillStyle = major ? '#fff' : 'rgba(255,255,255,.6)';
        ctx.fillRect(px - 1, y + (major ? 3 : 8) * S, 2, (major ? 8 : 5) * S);
      }
      if (lab) this.text(lab, px, y + 26 * S, (am % 90 === 0 ? 18 : 13) * S, am === 0 ? '#ff6b6b' : '#fff', 'center', { shadow: false });
    }
    ctx.restore();
    ctx.fillStyle = '#ffe94a'; ctx.beginPath(); ctx.moveTo(W / 2, y + h + 5 * S); ctx.lineTo(W / 2 - 6 * S, y + h + 13 * S); ctx.lineTo(W / 2 + 6 * S, y + h + 13 * S); ctx.fill();
    this.text(String(Math.round(heading)).padStart(3, '0'), W / 2, y + h + 31 * S, 14 * S, '#fff', 'center');
  }

  // ---- minimap -----------------------------------------------------------------------------------------------------------------
  minimap(s, W, S) {
    const ctx = this.ctx;
    const size = 214 * S, x = W - size - 22 * S, y = 20 * S;
    const view = 300; // metres across
    const px = s.pos[0], pz = s.pos[2];
    ctx.save();
    ctx.shadowColor = 'rgba(0,0,0,.5)'; ctx.shadowBlur = 16 * S;
    ctx.fillStyle = '#2d86d8'; ctx.fillRect(x, y, size, size);
    ctx.shadowBlur = 0;
    ctx.beginPath(); ctx.rect(x, y, size, size); ctx.clip();
    const scale = size / view; // px per metre
    const toX = (wx) => x + size / 2 + (wx - px) * scale;
    const toY = (wz) => y + size / 2 + (wz - pz) * scale;
    if (this.map) {
      const k = this.map.width / WORLD;
      const sx = (px + WORLD / 2 - view / 2) * k, sy = (pz + WORLD / 2 - view / 2) * k, sw = view * k;
      ctx.imageSmoothingEnabled = true;
      try { ctx.drawImage(this.map, sx, sy, sw, sw, x, y, size, size); } catch (e) { /* source rectangle outside the image */ }
    }
    this.mapOverlays(ctx, s, toX, toY, scale, size / 2, true, S);
    // player arrow
    this.arrow(ctx, x + size / 2, y + size / 2, s.yaw, 10 * S);
    ctx.restore();
    ctx.lineWidth = 3 * S; ctx.strokeStyle = '#fff'; ctx.strokeRect(x, y, size, size);
    // stat boxes
    const by = y + size + 8 * S, bw = 100 * S, bh = 30 * S;
    this.skew(W - 22 * S - bw * 2 - 8 * S, by, bw, bh, 'rgba(8,12,44,.7)', -0.25, 'rgba(255,255,255,.3)');
    drawPerson(ctx, W - 22 * S - bw * 2 + 6 * S, by + bh / 2 + 1, 24 * S);
    this.text(String(s.alive), W - 22 * S - bw - 18 * S, by + bh - 6 * S, 24 * S, '#fff', 'right');
    this.skew(W - 22 * S - bw, by, bw, bh, 'rgba(8,12,44,.7)', -0.25, 'rgba(255,255,255,.3)');
    drawSkull(ctx, W - 22 * S - bw + 18 * S, by + bh / 2 + 1, 24 * S, '#ffd23a');
    this.text(String(s.kills), W - 22 * S - 12 * S, by + bh - 6 * S, 24 * S, '#fff', 'right');
    this.minimapBottom = by + bh;
  }

  arrow(ctx, x, y, yaw, r) {
    // facing in world (x,z): (-sin yaw, -cos yaw); on the north-up map that is screen (fx, fz)
    const fx = -Math.sin(yaw), fz = -Math.cos(yaw);
    const a = Math.atan2(fz, fx);
    ctx.save();
    ctx.translate(x, y); ctx.rotate(a);
    ctx.fillStyle = '#fff'; ctx.strokeStyle = '#0b1030'; ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.moveTo(r, 0); ctx.lineTo(-r * 0.8, r * 0.75); ctx.lineTo(-r * 0.35, 0); ctx.lineTo(-r * 0.8, -r * 0.75); ctx.closePath();
    ctx.stroke(); ctx.fill();
    ctx.restore();
  }

  /** Storm circles, bus route and so on, shared by the minimap and the full map. */
  mapOverlays(ctx, s, toX, toY, scale, half, mini, S) {
    for (const car of s.vehicles || []) {
      if (mini && car.occupied) continue;
      const x = toX(car.x), y = toY(car.z), size = (mini ? 3.5 : 4.5) * S;
      ctx.fillStyle = car.occupied ? '#ffbd66' : '#70efff';
      ctx.strokeStyle = '#0a2440'; ctx.lineWidth = 1.5 * S;
      ctx.fillRect(x - size, y - size * 0.6, size * 2, size * 1.2);
      ctx.strokeRect(x - size, y - size * 0.6, size * 2, size * 1.2);
    }
    // supply drops: a pulsing blue crate, pinned to the edge of the minimap when it is out of view
    for (const d of s.drops || []) {
      let x = toX(d.x), y = toY(d.z);
      if (mini) {
        const cx = toX(s.pos[0]), cy = toY(s.pos[2]), lim = half - 10 * S, dx = x - cx, dy = y - cy, m = Math.max(Math.abs(dx), Math.abs(dy));
        if (m > lim) { x = cx + (dx * lim) / m; y = cy + (dy * lim) / m; }
      }
      const r = (mini ? 6 : 9) * S, pulse = 0.5 + 0.5 * Math.sin(performance.now() / 220);
      ctx.save();
      ctx.strokeStyle = `rgba(110,185,255,${0.35 + 0.45 * pulse})`; ctx.lineWidth = 2.5 * S;
      ctx.beginPath(); ctx.arc(x, y, r * (1.6 + 0.6 * pulse), 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
      drawSupply(ctx, x, y, r, d.air, S);
      if (!mini) {
        ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.font = `italic 900 ${15 * S}px ${FONT}`; ctx.lineWidth = 5 * S; ctx.strokeStyle = 'rgba(8,12,44,.9)'; ctx.lineJoin = 'round';
        ctx.strokeText('SUPPLY DROP', x, y + r * 2.4); ctx.fillStyle = '#bfe0ff'; ctx.fillText('SUPPLY DROP', x, y + r * 2.4);
        ctx.restore();
      }
    }
    const st = s.storm;
    if (st.on) {
      // purple storm outside the current circle
      ctx.save();
      ctx.fillStyle = 'rgba(120, 50, 230, .38)';
      ctx.beginPath();
      const big = 20000;
      ctx.rect(toX(st.cx) - big, toY(st.cz) - big, big * 2, big * 2);
      ctx.arc(toX(st.cx), toY(st.cz), st.r * scale, 0, Math.PI * 2, true);
      ctx.fill('evenodd');
      ctx.strokeStyle = 'rgba(190, 120, 255, .95)'; ctx.lineWidth = (mini ? 2.5 : 3.5) * S;
      ctx.beginPath(); ctx.arc(toX(st.cx), toY(st.cz), st.r * scale, 0, Math.PI * 2); ctx.stroke();
      // the next safe zone
      ctx.strokeStyle = '#fff'; ctx.lineWidth = (mini ? 2.5 : 3.5) * S; ctx.setLineDash([8 * S, 5 * S]);
      ctx.beginPath(); ctx.arc(toX(st.ncx), toY(st.ncz), st.nr * scale, 0, Math.PI * 2); ctx.stroke();
      ctx.restore();
    }
    if (s.bus.on) {
      const bx = toX(s.bus.x), bz = toY(s.bus.z);
      ctx.save();
      ctx.strokeStyle = 'rgba(255,255,255,.65)'; ctx.lineWidth = 2 * S; ctx.setLineDash([10 * S, 8 * S]);
      ctx.beginPath(); ctx.moveTo(bx - s.bus.dx * 2400 * scale, bz - s.bus.dz * 2400 * scale); ctx.lineTo(bx + s.bus.dx * 2400 * scale, bz + s.bus.dz * 2400 * scale); ctx.stroke();
      ctx.setLineDash([]);
      ctx.translate(bx, bz); ctx.rotate(Math.atan2(s.bus.dz, s.bus.dx));
      ctx.fillStyle = '#3fa0ff'; ctx.strokeStyle = '#fff'; ctx.lineWidth = 2;
      const r = (mini ? 8 : 12) * S;
      ctx.beginPath(); ctx.moveTo(r * 1.3, 0); ctx.lineTo(-r, r * 0.8); ctx.lineTo(-r, -r * 0.8); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.restore();
    }
  }

  // ---- storm info -----------------------------------------------------------------------------------------------------------------
  stormInfo(s, W, S) {
    const st = s.storm;
    if (!st.on || s.ph === 0) return;
    const ctx = this.ctx;
    const size = 214 * S;
    const x = W - size - 22 * S - 0, y = (this.minimapBottom || 270 * S) + 10 * S;
    const w = size, h = 46 * S;
    const closing = st.state === 1;
    const done = st.state === 2; // the final circle has closed: nothing left to count down
    const col = closing ? '#ff9a3d' : '#b78bff';
    this.skew(x, y, w, h, 'rgba(8,12,44,.72)', -0.25, col);
    drawStorm(ctx, x + 26 * S, y + h / 2, 34 * S, col);
    this.text(closing ? 'STORM CLOSING' : done ? 'FINAL ZONE' : 'STORM FORMS IN', x + 54 * S, y + 18 * S, 15 * S, '#cfd8ff');
    this.text(done ? 'GO!' : fmtTime(st.timer), x + 54 * S, y + h - 8 * S, 28 * S, '#fff');
    this.text(`PHASE ${Math.min(st.phase + 1, STORM_PHASES)}`, x + w - 10 * S, y + h - 10 * S, 16 * S, col, 'right');
    this.stormBottom = y + h;
    this.supplyInfo(s, W, S);
    if (!st.in) {
      const pulse = 0.55 + 0.45 * Math.sin(this.time * 6);
      this.text(`IN THE STORM  -${st.dps} HP/s`, W / 2, 112 * S, 30 * S, `rgba(255,120,150,${0.6 + pulse * 0.4})`, 'center');
    }
  }

  // ---- supply drops ----------------------------------------------------------------------------------------------------------------
  /** A small panel under the storm box: how far the nearest supply drop is and whether it is still in the air. */
  supplyInfo(s, W, S) {
    const drops = s.drops || [];
    if (!drops.length) return;
    let best = null, bd = Infinity;
    for (const d of drops) { const dist = Math.hypot(d.x - s.pos[0], d.z - s.pos[2]); if (dist < bd) { bd = dist; best = d; } }
    const size = 214 * S, x = W - size - 22 * S, y = this.stormBottom + 8 * S, w = size, h = 42 * S;
    this.skew(x, y, w, h, 'rgba(8,12,44,.72)', -0.25, '#4aa3ff');
    drawSupply(this.ctx, x + 26 * S, y + h * 0.6, 8 * S, best.air, S);
    this.text(best.air ? 'SUPPLY DROP LANDING' : 'SUPPLY DROP READY', x + 54 * S, y + 17 * S, 14 * S, '#cfe4ff');
    this.text(`${Math.round(bd)} M`, x + 54 * S, y + h - 8 * S, 22 * S, '#fff');
    if (drops.length > 1) this.text(`x${drops.length}`, x + w - 10 * S, y + h - 10 * S, 16 * S, '#6fb5ff', 'right');
    this.stormBottom = y + h;
  }

  // ---- kill feed ---------------------------------------------------------------------------------------------------------------------
  feed(s, W, S) {
    const ctx = this.ctx;
    let y = (this.stormBottom || this.minimapBottom || 300 * S) + 12 * S;
    const xr = W - 22 * S;
    for (const f of s.feed.slice(-6)) {
      const a = Math.max(0, Math.min(1, (7 - f.age) / 1.2, f.age / 0.12 + 0.2));
      ctx.save(); ctx.globalAlpha = a;
      const mine = f.me, you = f.you;
      const killer = f.s ? 'The Storm' : (f.k || f.w || 'Fall');
      const line = `${killer}  ▸  ${f.v}`;
      ctx.font = `italic 900 ${19 * S}px ${FONT}`;
      const tw = ctx.measureText(line).width;
      const w = tw + 24 * S, h = 28 * S;
      this.skew(xr - w, y, w, h, mine ? 'rgba(255,210,40,.92)' : you ? 'rgba(255,70,90,.88)' : 'rgba(8,12,44,.7)', -0.25);
      this.text(line, xr - 12 * S, y + h - 7 * S, 19 * S, mine ? '#10163d' : '#fff', 'right', { shadow: !mine });
      ctx.restore();
      y += h + 5 * S;
    }
  }

  // ---- toast + notices ---------------------------------------------------------------------------------------------------------------------
  toasts(s, W, S) {
    let y = 128 * S;
    for (const t of s.toast) {
      const [txt, secs, style] = t;
      const a = Math.min(1, secs / 0.5, 1);
      const ctx = this.ctx;
      ctx.save(); ctx.globalAlpha = a;
      ctx.font = `italic 900 ${28 * S}px ${FONT}`;
      const w = ctx.measureText(txt.toUpperCase()).width + 64 * S;
      const col = style === 2 ? 'rgba(255,120,30,.92)' : style === 1 ? 'rgba(130,70,255,.92)' : style === 3 ? 'rgba(255,60,80,.92)' : 'rgba(30,140,255,.92)';
      this.skew(W / 2 - w / 2, y, w, 44 * S, col, -0.25);
      this.text(txt.toUpperCase(), W / 2, y + 32 * S, 28 * S, '#fff', 'center');
      ctx.restore();
      y += 52 * S;
    }
  }

  notice(s, W, H, S) {
    let y = H - 150 * S;
    for (const n of this.notices.slice().reverse()) {
      const a = Math.min(1, (3.2 - n.age) / 0.6, n.age / 0.1 + 0.3);
      const ctx = this.ctx;
      ctx.save(); ctx.globalAlpha = a;
      const col = n.r >= 0 ? RARITY[n.r] : n.mat != null ? MAT_COLORS[n.mat] : '#fff';
      ctx.font = `italic 900 ${20 * S}px ${FONT}`;
      const w = ctx.measureText(n.txt.toUpperCase()).width + 30 * S;
      this.skew(36 * S, y - 22 * S, w, 28 * S, 'rgba(8,12,44,.72)', -0.25);
      this.skew(36 * S, y - 22 * S, 5 * S, 28 * S, col, -0.25);
      this.text(n.txt.toUpperCase(), 50 * S, y - 2 * S, 20 * S, '#fff');
      ctx.restore();
      y -= 34 * S;
    }
  }

  bannersDraw(s, W, H, S) {
    const ctx = this.ctx;
    for (const b of this.banners) {
      const pop = Math.min(1, b.age / 0.18);
      const a = Math.min(1, (2.8 - b.age) / 0.5);
      const scale = 0.6 + 0.4 * (1 - Math.pow(1 - pop, 3)) + Math.max(0, 0.15 - b.age) * 1.5;
      ctx.save(); ctx.globalAlpha = a;
      ctx.translate(W / 2, H * 0.62); ctx.scale(scale, scale);
      this.text('ELIMINATED', 0, 0, 46 * S, '#ffe94a', 'center');
      this.text(b.name, 0, 42 * S, 34 * S, '#ffffff', 'center');
      ctx.restore();
    }
  }

  // ---- prompts ------------------------------------------------------------------------------------------------------------------------------
  prompt(s, W, H, S) {
    if (s.vehicle) return; // driving controls already include E to exit
    const p = s.prompt;
    if (!p || s.mode === 'bus' || s.mode === 'freefall' || s.mode === 'glide') return;
    const w = 300 * S, h = 62 * S, x = W / 2 - w / 2 + 120 * S, y = H / 2 + 60 * S;
    const col = RARITY[p.rar] || '#fff';
    this.skew(x, y, w, h, 'rgba(8,12,44,.82)', -0.25);
    this.skew(x, y, 6 * S, h, col, -0.25);
    // key cap
    this.skew(x + 18 * S, y + 14 * S, 34 * S, 34 * S, '#fff', -0.15);
    this.text('E', x + 35 * S, y + 42 * S, 28 * S, '#10163d', 'center', { shadow: false });
    const verb = { vehicle: 'VEHICLE', supply: 'OPEN SUPPLY DROP', chest: 'OPEN CHEST', ammobox: 'SEARCH AMMO BOX', llama: 'OPEN SUPPLY LLAMA', w: 'PICK UP', u: 'PICK UP' }[p.kind] || 'COLLECT';
    this.text(verb, x + 66 * S, y + 24 * S, 15 * S, '#b9c9ff');
    this.text(p.txt + (p.cnt > 1 ? `  x${p.cnt}` : ''), x + 66 * S, y + 50 * S, 24 * S, col);
  }

  heal(s, W, H, S) {
    if (s.heal < 0) return;
    const w = 260 * S, h = 12 * S, x = W / 2 - w / 2, y = H - 130 * S;
    this.skew(x - 3, y - 3, w + 6, h + 6, 'rgba(8,12,44,.8)');
    this.skew(x, y, w * s.heal, h, '#6aff9a');
    this.text('USING ITEM', W / 2, y - 12 * S, 18 * S, '#fff', 'center');
  }

  busPrompts(s, W, H, S) {
    if (s.mode === 'bus') {
      const pulse = 0.65 + 0.35 * Math.sin(this.time * 5);
      this.text('PRESS SPACE TO JUMP FROM THE BATTLE BUS', W / 2, H * 0.2, 38 * S, `rgba(255,255,255,${pulse})`, 'center');
      this.text(`The bus leaves the island in ${fmtTime(s.bus.left)}`, W / 2, H * 0.2 + 36 * S, 20 * S, '#bcd8ff', 'center');
    } else if (s.mode === 'freefall') {
      this.text('PRESS SPACE TO OPEN GLIDER', W / 2, H * 0.2, 34 * S, '#fff', 'center');
      this.altimeter(s, W, H, S);
    } else if (s.mode === 'glide') {
      this.altimeter(s, W, H, S);
    }
  }

  altimeter(s, W, H, S) {
    const ctx = this.ctx;
    const agl = Math.max(0, s.agl || 0);
    const x = 36 * S, y = H / 2 - 120 * S, h = 240 * S;
    ctx.save();
    ctx.fillStyle = 'rgba(8,12,44,.6)'; ctx.fillRect(x, y, 16 * S, h);
    const k = Math.max(0, Math.min(1, agl / 300));
    ctx.fillStyle = k < 0.25 ? '#ff7d5a' : '#7dd3ff'; ctx.fillRect(x, y + h * (1 - k), 16 * S, h * k);
    ctx.restore();
    this.text(`${Math.round(agl)} m`, x + 26 * S, y + h * (1 - k) + 8 * S, 24 * S, '#fff');
    this.text('ALTITUDE', x - 4 * S, y - 10 * S, 14 * S, '#bcd8ff');
  }

  spectating(s, W, H, S) {
    if (!s.spec) return;
    this.text('SPECTATING', W / 2, H - 120 * S, 22 * S, '#cfe0ff', 'center');
    this.text(s.spec, W / 2, H - 80 * S, 46 * S, '#fff', 'center');
    this.text('◀  Left / Right arrows  or click to switch player  ▶', W / 2, H - 46 * S, 17 * S, '#bcd0ff', 'center', { italic: false, weight: 600 });
  }

  // ---- name tags (opt-in setting): name and health / shield bars above nearby players -------------------------------------------
  nameTags(s, W, H, S) {
    if (!s.tags || !s.tags.length) return;
    const ctx = this.ctx;
    for (const t of s.tags) {
      const x = (t.x * 0.5 + 0.5) * W, y = (1 - (t.y * 0.5 + 0.5)) * H;
      const k = Math.max(0.55, Math.min(1, 1.15 - t.d / 100));
      const bw = 78 * S * k, bh = 6 * S * k;
      ctx.save();
      ctx.globalAlpha = Math.max(0.35, Math.min(1, 1.3 - t.d / 80));
      this.text(t.n, x, y - 12 * S * k, 17 * S * k, '#fff', 'center');
      ctx.fillStyle = 'rgba(8,12,44,.75)'; ctx.fillRect(x - bw / 2 - 2, y - 8 * S * k, bw + 4, bh * 2 + 5);
      ctx.fillStyle = '#4dd6ff'; ctx.fillRect(x - bw / 2, y - 6 * S * k, bw * Math.max(0, Math.min(1, t.sh)), bh);
      ctx.fillStyle = '#7dff5a'; ctx.fillRect(x - bw / 2, y - 6 * S * k + bh + 1, bw * Math.max(0, Math.min(1, t.hp)), bh);
      ctx.restore();
    }
  }

  // ---- floating numbers -------------------------------------------------------------------------------------------------------------------------------
  damageNumbers(s, W, H, S) {
    for (const d of s.dmg) {
      if (d.age > 2) continue;
      const x = (d.x * 0.5 + 0.5) * W, y = (1 - (d.y * 0.5 + 0.5)) * H;
      const a = Math.max(0, 1 - d.age / 1.0);
      const size = (d.k === 2 ? 36 : 26) * S * (1 + Math.max(0, 0.25 - d.age) * 2);
      const col = d.k === 2 ? '#ffc933' : d.k === 1 ? '#66c4ff' : '#ffffff';
      this.ctx.save(); this.ctx.globalAlpha = a;
      this.text(String(d.a), x, y, size, col, 'center');
      this.ctx.restore();
    }
  }

  // ---- sound directions: a ring around the crosshair showing where the footsteps (white) and shots (red) come from ----------
  soundIndicators(s, W, H, S) {
    if (!this.showSounds || !s.snd || !s.snd.length) return;
    const ctx = this.ctx;
    // wider than tall, so a sound from the left clears the character the shoulder camera puts there (how far left of the
    // crosshair it stands goes with the height of the screen, so the width follows the height on narrow windows too)
    const cx = W / 2, cy = H / 2, RX = Math.min(W / 2 - 60 * S, Math.max(H * 0.42, Math.min(W * 0.3, H * 0.5))), RY = H * 0.28;
    // the ellipse's own angle for the point in direction `th`, and how far from the centre that point is
    const param = (rx, ry, th) => Math.atan2(rx * Math.sin(th), ry * Math.cos(th));
    const reach = (rx, ry, th) => 1 / Math.hypot(Math.cos(th) / rx, Math.sin(th) / ry);
    // solid while fresh, then fading out; nearer sounds are stronger and bigger
    const strength = (m) => Math.min(1, m.t * 2.5) * (0.45 + 0.55 * m.l);
    // shots over steps (an enemy walking and shooting stays red), and the strongest of each on top
    const marks = s.snd.slice().sort((a, b) => a.k - b.k || strength(a) - strength(b));
    for (const m of marks) {
      const shot = m.k === 1;
      const col = shot ? '#ff5a36' : '#ffffff';
      const alpha = strength(m);
      if (alpha < 0.02) continue;
      const fresh = Math.max(0, (m.t - 0.85) / 0.15); // each new step or shot makes the marker swell for a moment
      const ang = m.a - Math.PI / 2; // canvas angles start at 3 o'clock, the game's bearings at 12
      const span = 0.15 + 0.12 * m.l;
      const grow = fresh * 8 * S;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.lineCap = 'round';
      const arc = (out, sp, lw, stroke) => {
        const rx = RX + grow + out, ry = RY + grow + out;
        ctx.strokeStyle = stroke; ctx.lineWidth = lw;
        ctx.beginPath(); ctx.ellipse(cx, cy, rx, ry, 0, param(rx, ry, ang - sp), param(rx, ry, ang + sp)); ctx.stroke();
      };
      arc(0, span, (12 + 4 * m.l) * S, 'rgba(8,12,40,.7)');
      arc(0, span, (6 + 4 * m.l) * S, col);
      // and a thinner wave further out
      ctx.globalAlpha = alpha * 0.65;
      arc(14 * S, span * 0.7, 6 * S, 'rgba(8,12,40,.55)');
      arc(14 * S, span * 0.7, 3 * S, col);
      ctx.globalAlpha = alpha;
      const ir = reach(RX + grow, RY + grow, ang) - 40 * S, ix = cx + Math.cos(ang) * ir, iy = cy + Math.sin(ang) * ir;
      const size = (36 + 10 * m.l) * S;
      ctx.fillStyle = 'rgba(8,12,44,.65)'; ctx.beginPath(); ctx.arc(ix, iy, size * 0.58, 0, Math.PI * 2); ctx.fill();
      (shot ? drawShot : drawSteps)(ctx, ix, iy, size, col);
      ctx.restore();
    }
  }

  damageIndicators(s, W, H, S) {
    if (!s.ind || !s.ind.length) return;
    const ctx = this.ctx;
    for (const d of s.ind) {
      ctx.save();
      ctx.translate(W / 2, H / 2); ctx.rotate(d.a);
      const r = Math.min(W, H) * 0.34;
      const g = ctx.createRadialGradient(0, -r, 0, 0, -r, 90 * S);
      g.addColorStop(0, `rgba(255,40,50,${0.85 * d.t})`); g.addColorStop(1, 'rgba(255,40,50,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, -r, 90 * S, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }
  }
}

/** Draw the full-screen island map into its own canvas. */
export function drawFullMap(canvas, mapImage, s, pois, info = null) {
  const ctx = canvas.getContext('2d');
  const N = canvas.width;
  ctx.clearRect(0, 0, N, N);
  ctx.imageSmoothingEnabled = true;
  if (mapImage) ctx.drawImage(mapImage, 0, 0, N, N);
  const scale = N / WORLD;
  const toX = (x) => (x + WORLD / 2) * scale, toY = (z) => (z + WORLD / 2) * scale;
  // the lettered grid of the recreated maps: columns A..J west to east, rows 1..10 north to south
  if (info && info.grid > 0) {
    const g = info.grid, x0 = -5 * g;
    ctx.save();
    ctx.strokeStyle = 'rgba(255,255,255,.28)'; ctx.lineWidth = 1.5;
    ctx.beginPath();
    for (let k = 0; k <= 10; k++) {
      const a = toX(x0 + k * g), b = toY(x0 + k * g);
      ctx.moveTo(a, toY(x0)); ctx.lineTo(a, toY(-x0));
      ctx.moveTo(toX(x0), b); ctx.lineTo(toX(-x0), b);
    }
    ctx.stroke();
    ctx.font = `italic 900 22px ${FONT}`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.fillStyle = 'rgba(255,255,255,.75)';
    for (let k = 0; k < 10; k++) {
      ctx.fillText(String.fromCharCode(65 + k), toX(x0 + (k + 0.5) * g), toY(x0) + 16);
      ctx.fillText(String(k + 1), toX(x0) + 16, toY(x0 + (k + 0.5) * g));
    }
    ctx.restore();
  }
  const hud = { arrow: Hud.prototype.arrow, mapOverlays: Hud.prototype.mapOverlays };
  hud.mapOverlays(ctx, s, toX, toY, scale, N / 2, false, 1.4);
  // points of interest: nudge a label up or down when it would overlap another one or the player marker
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const px = toX(s.pos[0]), pz = toY(s.pos[2]);
  const taken = [{ x: px, y: pz, w: 56, h: 56 }, { x: px, y: pz - 32, w: 64, h: 26 }];
  const clash = (x, y, w, h) => taken.some((r) => Math.abs(r.x - x) < (r.w + w) / 2 && Math.abs(r.y - y) < (r.h + h) / 2);
  ctx.font = `italic 900 26px ${FONT}`;
  for (const p of pois) {
    const text = p.name.toUpperCase();
    const w = ctx.measureText(text).width + 10, h = 30;
    // (a place on the coast keeps its whole name on the map)
    const x = Math.min(Math.max(toX(p.x), w / 2 + 4), N - w / 2 - 4);
    let y = toY(p.z);
    for (const k of [0, -1, 1, -2, 2, -3, 3]) {
      const yy = toY(p.z) + k * h;
      if (!clash(x, yy, w, h)) { y = yy; break; }
    }
    taken.push({ x, y, w, h });
    ctx.lineWidth = 6; ctx.strokeStyle = 'rgba(8,12,44,.9)'; ctx.lineJoin = 'round';
    ctx.strokeText(text, x, y);
    ctx.fillStyle = '#fff'; ctx.fillText(text, x, y);
  }
  // you
  const pulse = 0.5 + 0.5 * Math.sin(performance.now() / 250);
  ctx.strokeStyle = `rgba(255,255,255,${0.35 + 0.4 * pulse})`; ctx.lineWidth = 3;
  ctx.beginPath(); ctx.arc(px, pz, 16 + pulse * 8, 0, Math.PI * 2); ctx.stroke();
  hud.arrow(ctx, px, pz, s.yaw, 16);
  ctx.font = `italic 900 22px ${FONT}`; ctx.lineWidth = 5; ctx.strokeStyle = 'rgba(8,12,44,.9)';
  const you = s.spec || 'YOU';
  ctx.strokeText(you, px, pz - 32); ctx.fillStyle = '#ffe94a'; ctx.fillText(you, px, pz - 32);
}
