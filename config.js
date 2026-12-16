/* Configuración del sistema de tiendas.
   SUPABASE_URL y SUPABASE_ANON_KEY salen de Supabase → Project Settings → API ("Project URL" y la llave "anon public").
   La llave "anon public" está hecha para ir en la página: las reglas de la base de datos protegen los datos.
   NUNCA pongas aquí la llave "service_role" ni ninguna contraseña. */
window.APP_CONFIG = {
  SUPABASE_URL: '',
  SUPABASE_ANON_KEY: '',
  SITE_URL: 'https://aledavison98.github.io/u-as-ia-1/',
  SUPPORT: { name: 'Nail Try-On Support', phone: '', email: '' }
};
