// Supabase Edge Function "telegram": te avisa por Telegram y te deja aprobar tiendas con un botón.
// Secretos (Supabase → Edge Functions → Secrets): TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, NOTIFY_SECRET.
// Opcionales: DEFAULT_FEE (49), TRIAL_DAYS (14), ADMIN_URL.  SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY ya vienen de Supabase.
// Comandos en el chat: /tiendas  /reporte

const esc = (s: unknown) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const money = (n: unknown) => '$' + Number(n || 0).toFixed(0);
const today = () => new Date().toISOString().slice(0, 10);
const addDays = (n: number) => { const d = new Date(); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };

export async function handle(req: Request, env: (k: string) => string, db: any, fetchFn: typeof fetch = fetch): Promise<Response> {
  const SECRET = env('NOTIFY_SECRET'), CHAT = env('TELEGRAM_CHAT_ID'), TOKEN = env('TELEGRAM_BOT_TOKEN');
  const FEE = Number(env('DEFAULT_FEE') || 49), TRIAL = Number(env('TRIAL_DAYS') || 14), ADMIN = env('ADMIN_URL');
  if (!SECRET || !CHAT || !TOKEN) return new Response('missing secrets', { status: 500 });
  const tg = async (method: string, body: unknown) => {
    const r = await fetchFn(`https://api.telegram.org/bot${TOKEN}/${method}`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    return r.json().catch(() => ({}));
  };
  const say = (text: string, extra: Record<string, unknown> = {}) => tg('sendMessage', { chat_id: CHAT, text, parse_mode: 'HTML', disable_web_page_preview: true, ...extra });
  const url = new URL(req.url);

  // 1) Una sola vez: abrir .../telegram?setup=TU_NOTIFY_SECRET para conectar el bot
  if (req.method === 'GET') {
    if (url.searchParams.get('setup') !== SECRET) return new Response('not found', { status: 404 });
    const hook = env('SUPABASE_URL').replace(/\/$/, '') + '/functions/v1/telegram';
    const r = await tg('setWebhook', { url: hook, secret_token: SECRET, allowed_updates: ['callback_query', 'message'] });
    await say('✅ Bot conectado al panel de tiendas. Te aviso aquí cuando una tienda se registre o pida un diseño.\nComandos: /tiendas /reporte');
    return new Response(r.ok ? 'Listo: el bot quedó conectado. Revisa tu Telegram.' : 'Error: ' + JSON.stringify(r), { status: r.ok ? 200 : 500 });
  }
  if (req.method !== 'POST') return new Response('no', { status: 405 });
  const body = await req.json().catch(() => null);

  // 2) Aviso de la base de datos (tienda nueva o diseño pedido)
  if (req.headers.get('x-webhook-secret') === SECRET && body && body.record) {
    const r = body.record;
    if (body.type === 'stores') {
      await say(`🆕 <b>Tienda nueva esperando aprobación</b>\n<b>${esc(r.name)}</b>\nDueño: ${esc(r.owner_name)}\nTel: ${esc(r.phone)}\nCorreo: ${esc(r.email)}\nDirección: ${esc(r.address)}`, {
        reply_markup: { inline_keyboard: [[{ text: `✅ Aprobar (${money(FEE)}/mes, ${TRIAL} días gratis)`, callback_data: 'ap:' + r.id }], [{ text: '❌ Rechazar', callback_data: 'rj:' + r.id }]] }
      });
    } else if (body.type === 'uploads') {
      const { data: st } = await db.from('stores').select('name').eq('id', r.store_id).maybeSingle();
      const { data: su } = await db.storage.from('uploads').createSignedUrl(r.path, 60 * 60 * 24 * 7);
      const caption = `🎨 <b>${esc(st && st.name)}</b> pide agregar este diseño` + (r.note ? `\n“${esc(r.note)}”` : '');
      const res = su ? await tg('sendPhoto', { chat_id: CHAT, photo: su.signedUrl, caption, parse_mode: 'HTML', ...(ADMIN ? { reply_markup: { inline_keyboard: [[{ text: 'Abrir panel para recortarlo', url: ADMIN }]] } } : {}) }) : { ok: false };
      if (!res.ok) await say(caption + '\n(No pude adjuntar la foto; mírala en el panel.)');
    }
    return new Response('ok');
  }

  // 3) Lo que tú haces en Telegram (botones y comandos)
  if (req.headers.get('x-telegram-bot-api-secret-token') === SECRET && body) {
    const cq = body.callback_query, msg = body.message;
    const from = String((cq && cq.from && cq.from.id) || (msg && msg.from && msg.from.id) || '');
    if (from !== CHAT) {   // solo tú
      if (cq) await tg('answerCallbackQuery', { callback_query_id: cq.id, text: 'No autorizado' });
      return new Response('ok');
    }
    if (cq) {
      const [act, id] = String(cq.data || '').split(':');
      const { data: s } = await db.from('stores').select('id,name,status').eq('id', id).maybeSingle();
      let note = 'No encontré la tienda';
      if (s && act === 'ap') {
        const { error } = await db.from('stores').update({ status: 'approved', monthly_fee: FEE, paid_until: addDays(TRIAL) }).eq('id', id);
        note = error ? 'Error: ' + error.message : `✅ Aprobada · ${money(FEE)}/mes · gratis hasta ${addDays(TRIAL)}`;
      } else if (s && act === 'rj') {
        const { error } = await db.from('stores').update({ status: 'rejected' }).eq('id', id);
        note = error ? 'Error: ' + error.message : '❌ Rechazada';
      }
      await tg('answerCallbackQuery', { callback_query_id: cq.id, text: note.slice(0, 190) });
      if (cq.message) await tg('editMessageText', { chat_id: cq.message.chat.id, message_id: cq.message.message_id, text: (cq.message.text || '') + '\n\n' + note });
      return new Response('ok');
    }
    const cmd = String((msg && msg.text) || '').trim().split(/\s|@/)[0];
    if (cmd === '/tiendas' || cmd === '/start') {
      const { data: S } = await db.from('stores').select('name,status,monthly_fee,paid_until');
      const act = (S || []).filter((s: any) => s.status === 'approved'), late = act.filter((s: any) => s.paid_until && s.paid_until < today());
      const pend = (S || []).filter((s: any) => s.status === 'pending');
      await say(`<b>Tiendas</b>\nActivas: ${act.length} · Pendientes: ${pend.length} · Pago vencido: ${late.length}\nIngreso mensual: ${money(act.reduce((t: number, s: any) => t + Number(s.monthly_fee || 0), 0))}` +
        (late.length ? '\n\n<b>Vencidas:</b>\n' + late.map((s: any) => `• ${esc(s.name)} (desde ${s.paid_until})`).join('\n') : '') +
        (pend.length ? '\n\n<b>Por aprobar:</b>\n' + pend.map((s: any) => '• ' + esc(s.name)).join('\n') : ''));
    } else if (cmd === '/reporte') {
      const since = addDays(-30);
      const [{ data: S }, { data: T }] = await Promise.all([db.from('stores').select('id,name').eq('status', 'approved'), db.from('store_stats').select('store_id,opens,tries,books').gte('day', since)]);
      const lines = (S || []).map((s: any) => {
        const t = (T || []).filter((x: any) => x.store_id === s.id).reduce((a: any, x: any) => ({ o: a.o + x.opens, t: a.t + x.tries, b: a.b + x.books }), { o: 0, t: 0, b: 0 });
        return { n: s.name, ...t };
      }).sort((a: any, b: any) => b.o - a.o);
      await say('<b>Últimos 30 días</b> (abrieron · probaron diseños · tocaron reservar)\n' + (lines.length ? lines.map((l: any) => `• ${esc(l.n)}: ${l.o} · ${l.t} · ${l.b}`).join('\n') : 'Sin tiendas activas.'));
    }
    return new Response('ok');
  }
  return new Response('unauthorized', { status: 401 });
}

// Arranque en Supabase (Deno)
// @ts-ignore: Deno solo existe en Supabase
if (typeof Deno !== 'undefined') {
  // @ts-ignore
  const { createClient } = await import('npm:@supabase/supabase-js@2.45.4');
  // @ts-ignore
  const env = (k: string) => Deno.env.get(k) ?? '';
  const db = createClient(env('SUPABASE_URL'), env('SUPABASE_SERVICE_ROLE_KEY'), { auth: { persistSession: false } });
  // @ts-ignore
  Deno.serve((req: Request) => handle(req, env, db));
}
