// Password-protects the operator board with HTTP Basic Auth.
// Credentials come from the OPS_USER and OPS_PASSWORD environment variables in the Vercel project.
// To revoke access, change OPS_PASSWORD and redeploy. If either variable is missing, the board is locked.
export const config = { matcher: ["/ops", "/ops.html", "/ops.js"] };

function safeEqual(a, b) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

export default function middleware(request) {
  const user = process.env.OPS_USER;
  const pass = process.env.OPS_PASSWORD;
  const header = request.headers.get("authorization") || "";
  if (user && pass && header.startsWith("Basic ")) {
    let decoded = "";
    try {
      decoded = atob(header.slice(6));
    } catch {
      decoded = "";
    }
    const i = decoded.indexOf(":");
    if (i > -1 && safeEqual(decoded.slice(0, i), user) && safeEqual(decoded.slice(i + 1), pass)) return; // let the request through
  }
  return new Response("Login required.", {
    status: 401,
    headers: { "WWW-Authenticate": 'Basic realm="Baltistan Cargo operator board", charset="UTF-8"', "Cache-Control": "no-store" },
  });
}
