// claude-proxy — CORS-safe Anthropic API relay
// Receives requests from the browser, forwards to Anthropic, returns response
// with CORS headers so mldashboard.mentorlearn.com is not blocked.

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'POST, OPTIONS',
  'Access-Control-Allow-Headers': 'content-type, x-api-key, anthropic-version, anthropic-dangerous-direct-browser-clients',
};

Deno.serve(async (req: Request) => {
  // Handle CORS preflight
  if (req.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: CORS });
  }

  try {
    const rawBody = await req.text();
    let bodyToSend = rawBody;

    // Priority 1: server-side secret (most secure)
    // Priority 2: key embedded in request body by the browser interceptor
    // Priority 3: x-api-key header (may be stripped by Supabase gateway)
    let apiKey = Deno.env.get('ANTHROPIC_API_KEY') || req.headers.get('x-api-key') || '';

    if (!apiKey) {
      try {
        const parsed = JSON.parse(rawBody);
        if (parsed._ak) {
          apiKey = parsed._ak;
          delete parsed._ak;
          bodyToSend = JSON.stringify(parsed);
        }
      } catch (_) { /* ignore parse errors */ }
    } else {
      // Even if we have the key from env/header, still strip _ak from body if present
      try {
        const parsed = JSON.parse(rawBody);
        if (parsed._ak) {
          delete parsed._ak;
          bodyToSend = JSON.stringify(parsed);
        }
      } catch (_) { /* ignore */ }
    }

    const resp = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'x-api-key': apiKey.trim(),
        'anthropic-version': req.headers.get('anthropic-version') || '2023-06-01',
        'content-type': 'application/json',
      },
      body: bodyToSend,
    });

    const data = await resp.text();
    return new Response(data, {
      status: resp.status,
      headers: { ...CORS, 'content-type': 'application/json' },
    });
  } catch (err) {
    return new Response(JSON.stringify({ error: String(err) }), {
      status: 500,
      headers: { ...CORS, 'content-type': 'application/json' },
    });
  }
});
