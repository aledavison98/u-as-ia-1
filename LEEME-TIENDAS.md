# Sistema de tiendas: cómo encenderlo

Páginas del sitio:

| Página | Para quién | Qué hace |
|---|---|---|
| `index.html?s=nombre-tienda` | La clienta que escanea el QR | Probador con solo los diseños de esa tienda |
| `portal.html` | Dueño de la tienda | Crear cuenta, ver su QR y póster, elegir diseños del catálogo y pedir diseños nuevos con fotos |
| `admin.html` | Tú | Aprobar tiendas, cuotas, pagos, notas privadas, recortar los diseños que piden, ver el uso de cada tienda (solo tú) |
| Telegram | Tú | Aviso de cada tienda nueva con botón Aprobar/Rechazar, aviso de cada diseño pedido con la foto, comandos /tiendas y /reporte |
| `index.html` (sin `?s=`) | Tu demo | Todos los diseños |

## Paso 1: crear el proyecto (gratis)
1. Entra a supabase.com y crea una cuenta y un proyecto (región: US East). La contraseña de la base de datos guárdala tú; no me la mandes.
2. **SQL Editor → New query** → pega todo `schema.sql` → **Run**.
3. **Authentication → Users → Add user**: crea tu usuario de administrador (tu correo y tu contraseña).
4. En el SQL Editor corre esta línea con tu correo:
   `insert into public.admins (user_id) select id from auth.users where email = 'TU_CORREO' on conflict do nothing;`
5. **Authentication → URL Configuration**: en *Site URL* pon `https://aledavison98.github.io/u-as-ia-1/portal.html` (para que los correos de confirmación regresen al portal).

## Paso 2: conectar el sitio
En **Project Settings → API** copia *Project URL* y la llave *anon public* y pásamelas (o pégalas tú en `config.js`).
La llave *anon public* está hecha para ir en la página. **Nunca compartas la llave `service_role` ni contraseñas.**
En `config.js` pon también tu nombre o marca, teléfono y correo de soporte.

## Paso 3: avisos y aprobación por Telegram
1. En Telegram habla con **@BotFather** → `/newbot` (o usa un bot que ya tengas). Te da un *token*. Ese token **no me lo mandes**: lo pegas tú en Supabase.
2. Escríbele cualquier cosa a tu bot. Luego habla con **@userinfobot** para saber tu número de usuario (tu *chat ID*).
3. Supabase → **Edge Functions → Deploy a new function → Via Editor**. Nombre: `telegram`. Pega el contenido de `supabase/functions/telegram/index.ts`. Despliega.
   En la configuración de la función **apaga "Verify JWT"** (Telegram no manda ese permiso; la función tiene su propia clave).
4. **Edge Functions → Secrets**, agrega:
   - `TELEGRAM_BOT_TOKEN` = el token de @BotFather
   - `TELEGRAM_CHAT_ID` = tu número de @userinfobot
   - `NOTIFY_SECRET` = una clave inventada, solo letras y números, de 20 caracteres o más
   - `ADMIN_URL` = `https://aledavison98.github.io/u-as-ia-1/admin.html`
   - opcionales: `DEFAULT_FEE` (cuota al aprobar, 49) y `TRIAL_DAYS` (días gratis, 14)
5. En el **SQL Editor** corre (con tu proyecto y tu clave):
   ```sql
   select vault.create_secret('https://TU-PROYECTO.supabase.co/functions/v1/telegram', 'notify_url');
   select vault.create_secret('TU_NOTIFY_SECRET', 'notify_secret');
   ```
6. Abre una sola vez en el navegador: `https://TU-PROYECTO.supabase.co/functions/v1/telegram?setup=TU_NOTIFY_SECRET`
   Te debe llegar a Telegram "Bot conectado".

Desde ahí: cuando una tienda se registra te llega un mensaje con **Aprobar** y **Rechazar**. Solo tu usuario puede usar esos botones.

## Cómo funciona el día a día
1. La tienda entra a `portal.html`, crea su cuenta y confirma el correo.
2. Te llega el aviso a Telegram y la apruebas con un botón (o en **admin.html → Pendientes**, donde puedes poner otra cuota y otros días de prueba).
3. La tienda ve su QR, descarga el póster y lo pega en el mostrador.
4. La tienda pide diseños nuevos mandando fotos de esos diseños. Te llegan a Telegram. En **admin.html → Diseños pedidos → Recortar diseño**: tocas la cutícula, luego la punta, ajustas el ancho, le pones nombre y guardas. Sale en su probador al instante.
5. El uso (aperturas, diseños probados, toques en reservar) lo ves solo tú, en cada tienda del panel o con /reporte en Telegram. Si salió bien, descargas la imagen del reporte y se la enseñas.
6. Cuando te pague: **Tiendas → Abrir → Registrar pago** (extiende "pagado hasta" un mes).
7. Si pasan más de 7 días después de "pagado hasta", su probador se pausa solo. Vuelve en cuanto registras el pago.

## Seguridad (probado en Postgres)
- Una tienda solo ve su propia información; no puede ver otras tiendas, pagos ni tus notas.
- Una tienda no puede aprobarse sola, cambiar su cuota ni su fecha de pago.
- La clienta que escanea el QR solo recibe el nombre de la tienda, el link de citas y los diseños.
- Las fotos que mandan las tiendas son privadas (solo tú y esa tienda las ven).
- Los números de uso de cada tienda solo los ves tú.
- La cámara de la clienta nunca se graba ni se sube.
