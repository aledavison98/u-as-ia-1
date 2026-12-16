-- Nail Try-On · base de datos para tiendas (Supabase)
-- Cómo usarlo: Supabase → SQL Editor → New query → pega TODO este archivo → Run.
-- Se puede correr más de una vez sin romper nada.

create extension if not exists pgcrypto;

-- ───────── Administradores (tú) ─────────
create table if not exists public.admins (
  user_id uuid primary key references auth.users on delete cascade
);
alter table public.admins enable row level security;

create or replace function public.is_admin() returns boolean
language sql stable security definer set search_path = public as $$
  select exists (select 1 from public.admins where user_id = auth.uid());
$$;

drop policy if exists admins_self on public.admins;
create policy admins_self on public.admins for select using (user_id = auth.uid());

-- ───────── Tiendas ─────────
create table if not exists public.stores (
  id uuid primary key default gen_random_uuid(),
  owner uuid not null unique references auth.users on delete cascade,
  slug text not null unique check (slug ~ '^[a-z0-9-]{3,48}$'),
  name text not null check (char_length(name) between 2 and 60),
  owner_name text check (char_length(owner_name) <= 80),
  email text check (char_length(email) <= 120),
  phone text check (char_length(phone) <= 30),
  address text check (char_length(address) <= 200),
  booking_url text check (booking_url is null or booking_url ~ '^https://' and char_length(booking_url) <= 300),
  status text not null default 'pending' check (status in ('pending', 'approved', 'suspended', 'rejected')),
  plan text not null default 'standard',
  monthly_fee numeric(8, 2) not null default 0,
  paid_until date,
  builtin_designs text[] not null default '{}',
  created_at timestamptz not null default now(),
  approved_at timestamptz
);
alter table public.stores enable row level security;

drop policy if exists stores_read on public.stores;
drop policy if exists stores_insert on public.stores;
drop policy if exists stores_update on public.stores;
drop policy if exists stores_delete on public.stores;
create policy stores_read   on public.stores for select using (owner = auth.uid() or public.is_admin());
create policy stores_insert on public.stores for insert with check (owner = auth.uid());
create policy stores_update on public.stores for update using (owner = auth.uid() or public.is_admin()) with check (owner = auth.uid() or public.is_admin());
create policy stores_delete on public.stores for delete using (public.is_admin());

-- El dueño de la tienda no puede cambiar su estado, su pago ni su link; solo tú.
create or replace function public.guard_store() returns trigger
language plpgsql set search_path = public as $$
begin
  -- tú (admin) o el panel de Supabase pueden cambiar todo; la tienda no
  if public.is_admin() or current_user not in ('anon', 'authenticated') then
    if tg_op = 'UPDATE' and new.status = 'approved' and old.status <> 'approved' and new.approved_at is null then
      new.approved_at := now();
    end if;
    return new;
  end if;
  if tg_op = 'INSERT' then
    new.status := 'pending'; new.plan := 'standard'; new.monthly_fee := 0; new.paid_until := null; new.approved_at := null;
    new.created_at := now();
    return new;
  end if;
  new.owner := old.owner; new.slug := old.slug; new.status := old.status; new.plan := old.plan;
  new.monthly_fee := old.monthly_fee; new.paid_until := old.paid_until; new.approved_at := old.approved_at; new.created_at := old.created_at;
  return new;
end $$;
drop trigger if exists stores_guard on public.stores;
create trigger stores_guard before insert or update on public.stores for each row execute function public.guard_store();

-- ───────── Notas privadas tuyas por tienda (la tienda no las ve) ─────────
create table if not exists public.store_notes (
  store_id uuid primary key references public.stores on delete cascade,
  notes text,
  updated_at timestamptz not null default now()
);
alter table public.store_notes enable row level security;
drop policy if exists notes_admin on public.store_notes;
create policy notes_admin on public.store_notes for all using (public.is_admin()) with check (public.is_admin());

-- ───────── Pagos (solo tú) ─────────
create table if not exists public.payments (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores on delete cascade,
  amount numeric(8, 2) not null check (amount >= 0),
  paid_on date not null default current_date,
  method text,
  note text,
  created_at timestamptz not null default now()
);
alter table public.payments enable row level security;
drop policy if exists payments_admin on public.payments;
create policy payments_admin on public.payments for all using (public.is_admin()) with check (public.is_admin());

-- ───────── Diseños propios de cada tienda (los recortas tú) ─────────
create table if not exists public.designs (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores on delete cascade,
  name text not null check (char_length(name) between 1 and 40),
  image_path text not null,
  sort int not null default 0,
  active boolean not null default true,
  created_at timestamptz not null default now()
);
alter table public.designs enable row level security;
drop policy if exists designs_read on public.designs;
drop policy if exists designs_admin on public.designs;
create policy designs_read on public.designs for select
  using (public.is_admin() or exists (select 1 from public.stores s where s.id = store_id and s.owner = auth.uid()));
create policy designs_admin on public.designs for all using (public.is_admin()) with check (public.is_admin());

-- ───────── Solicitudes de diseños nuevos: fotos de diseños que la tienda quiere agregar ─────────
create table if not exists public.uploads (
  id uuid primary key default gen_random_uuid(),
  store_id uuid not null references public.stores on delete cascade,
  path text not null,
  note text check (char_length(note) <= 300),
  status text not null default 'new' check (status in ('new', 'done', 'rejected')),
  created_at timestamptz not null default now()
);
alter table public.uploads enable row level security;
drop policy if exists uploads_read on public.uploads;
drop policy if exists uploads_insert on public.uploads;
drop policy if exists uploads_admin on public.uploads;
create policy uploads_read on public.uploads for select
  using (public.is_admin() or exists (select 1 from public.stores s where s.id = store_id and s.owner = auth.uid()));
create policy uploads_insert on public.uploads for insert
  with check (status = 'new' and exists (select 1 from public.stores s where s.id = store_id and s.owner = auth.uid() and s.status = 'approved'));
create policy uploads_admin on public.uploads for all using (public.is_admin()) with check (public.is_admin());

-- ───────── Uso: cuántas personas abren y prueban (para mostrarle valor a la tienda) ─────────
create table if not exists public.store_stats (
  store_id uuid not null references public.stores on delete cascade,
  day date not null default current_date,
  opens int not null default 0,
  tries int not null default 0,
  books int not null default 0,
  primary key (store_id, day)
);
alter table public.store_stats enable row level security;
drop policy if exists stats_read on public.store_stats;
create policy stats_read on public.store_stats for select using (public.is_admin());   -- solo tú ves los números

-- Permisos de tablas (la seguridad real la ponen las reglas de arriba, fila por fila)
grant usage on schema public to anon, authenticated;
grant select, insert, update, delete on public.admins, public.stores, public.store_notes, public.payments,
  public.designs, public.uploads, public.store_stats to authenticated;
revoke all on public.admins, public.stores, public.store_notes, public.payments, public.designs, public.uploads, public.store_stats from anon;

-- ───────── Lo único que ve el público (la clienta que escanea el QR) ─────────
-- Solo nombre, link de citas y diseños. Nunca correo, teléfono del dueño, dirección ni pagos.
create or replace function public.get_store(p_slug text) returns json
language sql stable security definer set search_path = public as $$
  select json_build_object(
    'name', s.name,
    'booking_url', s.booking_url,
    'active', ok,
    'builtin', case when ok then s.builtin_designs else '{}'::text[] end,
    'designs', case when ok then coalesce((
        select json_agg(json_build_object('id', d.id, 'name', d.name, 'path', d.image_path) order by d.sort, d.created_at)
        from public.designs d where d.store_id = s.id and d.active), '[]'::json) else '[]'::json end)
  from public.stores s,
       lateral (select s.status = 'approved' and (s.paid_until is null or s.paid_until >= current_date - 7) as ok) x
  where s.slug = p_slug;
$$;

create or replace function public.track(p_slug text, p_kind text) returns void
language plpgsql security definer set search_path = public as $$
declare sid uuid;
begin
  if p_kind not in ('open', 'try', 'book') then return; end if;
  select id into sid from public.stores where slug = p_slug and status = 'approved';
  if sid is null then return; end if;
  insert into public.store_stats (store_id, day, opens, tries, books)
  values (sid, current_date, (p_kind = 'open')::int, (p_kind = 'try')::int, (p_kind = 'book')::int)
  on conflict (store_id, day) do update set
    opens = least(store_stats.opens + excluded.opens, 100000),
    tries = least(store_stats.tries + excluded.tries, 100000),
    books = least(store_stats.books + excluded.books, 100000);
end $$;

revoke all on function public.get_store(text) from public;
revoke all on function public.track(text, text) from public;
grant execute on function public.get_store(text) to anon, authenticated;
grant execute on function public.track(text, text) to anon, authenticated;

-- ───────── Archivos ─────────
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('designs', 'designs', true, 2097152, array['image/jpeg', 'image/png', 'image/webp']),
       ('uploads', 'uploads', false, 10485760, array['image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'])
on conflict (id) do update set public = excluded.public, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "designs admin write" on storage.objects;
drop policy if exists "uploads owner insert" on storage.objects;
drop policy if exists "uploads read" on storage.objects;
drop policy if exists "uploads admin delete" on storage.objects;
create policy "designs admin write" on storage.objects for all to authenticated
  using (bucket_id = 'designs' and public.is_admin()) with check (bucket_id = 'designs' and public.is_admin());
create policy "uploads owner insert" on storage.objects for insert to authenticated
  with check (bucket_id = 'uploads' and (storage.foldername(name))[1] in
              (select id::text from public.stores where owner = auth.uid() and status = 'approved'));
create policy "uploads read" on storage.objects for select to authenticated
  using (bucket_id = 'uploads' and (public.is_admin() or (storage.foldername(name))[1] in
              (select id::text from public.stores where owner = auth.uid())));
create policy "uploads admin delete" on storage.objects for delete to authenticated
  using (bucket_id = 'uploads' and public.is_admin());

-- ───────── Avisos a Telegram (tienda nueva para aprobar, diseño nuevo pedido) ─────────
-- Llama a la función "telegram" de Supabase. La dirección y la clave se guardan en Vault (ver LEEME-TIENDAS.md).
-- Si el aviso falla, el registro de la tienda NO falla.
create extension if not exists pg_net;
create or replace function public.notify_telegram() returns trigger
language plpgsql security definer set search_path = public as $$
declare u text; k text;
begin
  begin
    select decrypted_secret into u from vault.decrypted_secrets where name = 'notify_url';
    select decrypted_secret into k from vault.decrypted_secrets where name = 'notify_secret';
    if u is not null and k is not null then
      perform net.http_post(url := u,
        headers := jsonb_build_object('Content-Type', 'application/json', 'x-webhook-secret', k),
        body := jsonb_build_object('type', tg_table_name, 'record', to_jsonb(new)));
    end if;
  exception when others then
    raise warning 'notify_telegram: %', sqlerrm;
  end;
  return new;
end $$;
revoke all on function public.notify_telegram() from public, anon, authenticated;
drop trigger if exists stores_notify on public.stores;
create trigger stores_notify after insert on public.stores for each row execute function public.notify_telegram();
drop trigger if exists uploads_notify on public.uploads;
create trigger uploads_notify after insert on public.uploads for each row execute function public.notify_telegram();

-- ───────── PASO FINAL: hazte administrador ─────────
-- 1) En Supabase → Authentication → Users → "Add user", crea tu usuario con tu correo y tu contraseña.
-- 2) Cambia el correo de abajo por el tuyo y corre SOLO esta línea:
-- insert into public.admins (user_id) select id from auth.users where email = 'TU_CORREO@ejemplo.com' on conflict do nothing;
