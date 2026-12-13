// CHIDAOBA: site configuration.
// Paste the two values from Supabase → Project Settings → API.
// The "anon public" key is designed to be public: the database's security rules protect all data.
window.CHD_CONFIG = {
  SUPABASE_URL: "https://tptxyvslbdkyypkmemig.supabase.co",
  SUPABASE_ANON_KEY: "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InRwdHh5dnNsYmRreXlwa21lbWlnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTM2MzQ4MTMsImV4cCI6MjEwOTIxMDgxM30.IKGgzTJ4Xbo5N4qykBrRumkpUbfT_T6TG3F4XsSdfWY",
  EMAIL: "chidaobaculture@gmail.com",
  WHATSAPP: "995595606670",
  // Cloudflare Turnstile "Site Key" (public). The matching Secret Key goes only into the Supabase Vault as turnstile_secret.
  TURNSTILE_SITE_KEY: "0x4AAAAAAGt0nvh-IABYwkwt"
};
