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
    const body = await req.text();

    // Use server-side secret if available, otherwise pass through the browser key
    const apiKey = Deno.env.get('ANTHROPIC_API_KEY') || req.headers.get('x-api-key') || '';

    const resp = await fetch('https://api.anthropic.com/v1/messages', {
      method: 'POST',
      headers: {
        'x-api-key': apiKey.trim(),
        'anthropic-version': req.headers.get('anthropic-version') || '2023-06-01',
        'content-type': 'application/json',
      },
      body,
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
