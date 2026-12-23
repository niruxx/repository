// Bind the private R2 bucket as PACKAGES. Serve at the hostname root.
export default {
  async fetch(request, env) {
    if (!['GET', 'HEAD'].includes(request.method)) return new Response(null, {status: 405});
    const pointer = await env.PACKAGES.get('current');
    if (!pointer) return new Response(null, {status: 404});
    const id = await pointer.text();
    const path = decodeURIComponent(new URL(request.url).pathname.slice(1)) || 'index.html';
    const file = await env.PACKAGES.get('snapshots/' + id + '/' + path);
    if (!file) return new Response(null, {status: 404});
    const headers = new Headers({'Cache-Control': 'no-cache', 'ETag': file.httpEtag});
    headers.set('Content-Type', path === 'index.html' ? 'text/html; charset=utf-8' : 'application/octet-stream');
    headers.set('Content-Length', String(file.size));
    return new Response(request.method === 'HEAD' ? null : file.body, {headers});
  }
};
