/* Piezas compartidas del portal de tiendas y del panel de administración. */
(() => {
  const C = window.APP_CONFIG || {};
  const U = {};
  U.cfg = C;
  U.ready = !!(C.SUPABASE_URL && C.SUPABASE_ANON_KEY && window.supabase);
  U.sb = U.ready ? window.supabase.createClient(C.SUPABASE_URL, C.SUPABASE_ANON_KEY, { auth: { persistSession: true, autoRefreshToken: true } }) : null;
  U.$ = id => document.getElementById(id);
  U.el = (tag, attrs, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v == null || v === false) continue;
      if (k === 'class') e.className = v; else if (k.startsWith('on')) e[k] = v; else if (k === 'text') e.textContent = v; else e.setAttribute(k, v === true ? '' : v);
    }
    for (const k of kids.flat()) if (k != null && k !== false) e.append(k instanceof Node ? k : document.createTextNode(String(k)));
    return e;
  };
  U.toast = (msg, bad) => {
    let t = U.$('toast'); if (!t) { t = U.el('div', { id: 'toast', role: 'status' }); document.body.append(t); }
    t.textContent = msg; t.className = 'show' + (bad ? ' bad' : ''); clearTimeout(U._tt); U._tt = setTimeout(() => t.className = '', 3200);
  };
  U.tryOnUrl = slug => (C.SITE_URL || location.href.replace(/[^/]*$/, '')) + '?s=' + encodeURIComponent(slug);
  U.publicDesignUrl = path => C.SUPABASE_URL + '/storage/v1/object/public/designs/' + path.split('/').map(encodeURIComponent).join('/');
  U.slugify = name => {
    const base = String(name || 'salon').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 36) || 'salon';
    return base + '-' + Math.random().toString(36).slice(2, 6);
  };
  U.money = n => '$' + Number(n || 0).toFixed(2).replace(/\.00$/, '');
  U.today = () => new Date().toISOString().slice(0, 10);
  U.addDays = (d, n) => { const x = new Date((d || U.today()) + 'T12:00:00'); x.setDate(x.getDate() + n); return x.toISOString().slice(0, 10); };
  U.addMonth = d => { const x = new Date((d || U.today()) + 'T12:00:00'); x.setMonth(x.getMonth() + 1); return x.toISOString().slice(0, 10); };
  U.fmtDate = d => d ? new Date((String(d).length === 10 ? d + 'T12:00:00' : d)).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' }) : '—';
  U.mapsUrl = a => 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(a || '');

  /* Código QR dibujado en un canvas (librería qrcode-generator, MIT) */
  U.qrCanvas = (text, px = 512, margin = 2) => {
    const q = qrcode(0, 'M'); q.addData(text); q.make();
    const n = q.getModuleCount(), cell = Math.floor(px / (n + margin * 2)), size = cell * (n + margin * 2);
    const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d');
    g.fillStyle = '#fff'; g.fillRect(0, 0, size, size); g.fillStyle = '#111';
    for (let r = 0; r < n; r++) for (let k = 0; k < n; k++) if (q.isDark(r, k)) g.fillRect((k + margin) * cell, (r + margin) * cell, cell, cell);
    return c;
  };
  U.download = (blob, name) => { const u = URL.createObjectURL(blob), a = U.el('a', { href: u, download: name }); document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 8000); };
  U.canvasBlob = (c, type = 'image/png', q) => new Promise(r => c.toBlob(r, type, q));

  /* Póster para imprimir y pegar en la tienda */
  U.poster = async (storeName, url) => {
    const W = 1275, H = 1650, c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
    const bg = g.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, '#fff6f8'); bg.addColorStop(1, '#fde3ea'); g.fillStyle = bg; g.fillRect(0, 0, W, H);
    g.textAlign = 'center'; g.fillStyle = '#2a1520';
    g.font = '600 46px system-ui, -apple-system, Segoe UI, sans-serif'; g.fillText(storeName, W / 2, 170);
    g.font = '800 92px system-ui, -apple-system, Segoe UI, sans-serif'; g.fillText('Try on your nails', W / 2, 300); g.fillText('before you book', W / 2, 405);
    const qr = U.qrCanvas(url, 720, 2), qx = (W - qr.width) / 2, qy = 480;
    g.fillStyle = '#fff'; g.shadowColor = 'rgba(80,20,40,.18)'; g.shadowBlur = 40; g.fillRect(qx - 20, qy - 20, qr.width + 40, qr.height + 40); g.shadowBlur = 0;
    g.drawImage(qr, qx, qy);
    g.fillStyle = '#2a1520'; g.font = '500 44px system-ui, -apple-system, Segoe UI, sans-serif';
    const y0 = qy + qr.height + 120;
    ['1. Scan with your phone camera', '2. Allow the camera', '3. Show the back of your hand'].forEach((t, i) => g.fillText(t, W / 2, y0 + i * 70));
    g.font = '400 28px system-ui, -apple-system, Segoe UI, sans-serif'; g.fillStyle = '#7a5563';
    g.fillText('Nothing is recorded or uploaded. It runs on your phone.', W / 2, H - 70);
    return U.canvasBlob(c);
  };

  /* Achica una foto antes de subirla (si el navegador la puede leer) */
  U.shrink = async (file, max = 2000) => {
    try {
      const bmp = await createImageBitmap(file); const k = Math.min(1, max / Math.max(bmp.width, bmp.height));
      const c = document.createElement('canvas'); c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
      c.getContext('2d').drawImage(bmp, 0, 0, c.width, c.height); bmp.close && bmp.close();
      const b = await U.canvasBlob(c, 'image/jpeg', .9); return b ? { blob: b, ext: 'jpg', type: 'image/jpeg' } : null;
    } catch (e) { return null; }
  };
  U.err = e => (e && (e.message || e.error_description || e.error)) || String(e);
  window.U = U;
})();
