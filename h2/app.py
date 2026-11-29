import base64
import json
import os
import subprocess
import uuid
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# Ambil konfigurasi dari Environment Variables (bisa diatur di dashboard/env)
CONFIG_PATH = os.getenv("CONFIG_PATH", "/app/config.json")
PANEL_PATH = os.getenv("PANEL_PATH", "/panel")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "ganti-token-rahasia-ini")
APP_PORT = int(os.getenv("APP_PORT", "2053"))

def load_config():
    with open(CONFIG_PATH, "r") as f:
        return json.load(f)

def save_and_reload(cfg):
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)
    subprocess.run(["pkill", "-x", "xray"], check=False)

def get_users():
    cfg = load_config()
    users = []
    if cfg.get("inbounds"):
        for c in cfg["inbounds"][0]["settings"].get("clients", []):
            users.append({
                "email": c.get("email", "user"),
                "uuid": c.get("id", "")
            })
    return users

HTML_PAGE = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Service Management Panel</title>
<style>
  body { font-family: system-ui, sans-serif; background: #0f172a; color: #f1f5f9; margin: 0; padding: 16px; }
  .container { max-width: 480px; margin: 0 auto; }
  .card { background: #1e293b; border-radius: 12px; padding: 16px; margin-bottom: 16px; border: 1px solid #334155; }
  h2 { margin: 0 0 12px; font-size: 18px; color: #38bdf8; }
  input { width: 100%; box-sizing: border-box; padding: 12px; margin-bottom: 10px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; font-size: 14px; }
  .btn-primary { width: 100%; padding: 12px; border: none; border-radius: 8px; background: #22c55e; color: #052e16; font-weight: 700; font-size: 15px; cursor: pointer; }
  .user-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
  .user-name { font-weight: 700; font-size: 16px; }
  .badge { background: #0284c7; padding: 3px 8px; border-radius: 6px; font-size: 12px; }
  .uuid-text { font-family: monospace; font-size: 12px; color: #94a3b8; word-break: break-all; margin-bottom: 12px; }
  .proto-title { font-size: 13px; font-weight: 700; margin: 10px 0 6px; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
  button.copy-btn { padding: 10px; border: none; border-radius: 8px; font-weight: 600; font-size: 13px; cursor: pointer; color: #fff; }
  .vless { background: #2563eb; }
  .vmess { background: #9333ea; }
  .trojan { background: #ea580c; }
  .del-btn { background: #dc2626; color: #fff; border: none; padding: 4px 10px; border-radius: 6px; font-size: 12px; cursor: pointer; }
  #toast { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%); background: #22c55e; color: #052e16; padding: 10px 18px; border-radius: 8px; font-weight: 700; display: none; }
</style>
</head>
<body>
<div class="container">
  <div class="card">
    <h2>Multi-Protocol Generator</h2>
    <input type="text" id="username" placeholder="Nama Akun (contoh: user1)" required>
    <input type="text" id="domain" placeholder="Domain / IP Server">
    <button class="btn-primary" onclick="createAccount()">+ Buat Akun</button>
  </div>
  <div id="accounts"></div>
</div>
<div id="toast">Link berhasil disalin!</div>

<script>
document.getElementById('domain').value = window.location.hostname;
const urlParams = new URLSearchParams(window.location.search);
const AUTH_TOKEN = urlParams.get('token') || '';

function authHeaders() {
  return {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer ' + AUTH_TOKEN
  };
}

function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.style.display = 'block';
  setTimeout(() => t.style.display = 'none', 2000);
}

function copyText(text) {
  navigator.clipboard.writeText(text).then(() => showToast('Akun disalin ke clipboard!'));
}

function makeLinks(user, uuid, host) {
  const vlessWs80 = `vless://${uuid}@${host}:80?encryption=none&security=none&type=ws&host=${host}&path=%2Fvless#${user}-VLESS-WS-80`;
  const vlessHu80 = `vless://${uuid}@${host}:80?encryption=none&security=none&type=httpupgrade&host=${host}&path=%2Fvless-httpup#${user}-VLESS-HU-80`;
  const vlessWs443 = `vless://${uuid}@${host}:443?encryption=none&security=tls&sni=${host}&type=ws&host=${host}&path=%2Fvless#${user}-VLESS-WS-443`;
  const vlessHu443 = `vless://${uuid}@${host}:443?encryption=none&security=tls&sni=${host}&type=httpupgrade&host=${host}&path=%2Fvless-httpup#${user}-VLESS-HU-443`;

  const vmessObj = (port, tls, net, path, tag) => 'vmess://' + btoa(JSON.stringify({
    v: "2", ps: tag, add: host, port: String(port), id: uuid, aid: "0",
    scy: "auto", net: net, type: "none", host: host, path: path, tls: tls, sni: tls ? host : ""
  }));

  const trojanWs80 = `trojan://${uuid}@${host}:80?security=none&type=ws&host=${host}&path=%2Ftrojan#${user}-TROJAN-WS-80`;
  const trojanHu80 = `trojan://${uuid}@${host}:80?security=none&type=httpupgrade&host=${host}&path=%2Ftrojan-httpup#${user}-TROJAN-HU-80`;
  const trojanWs443 = `trojan://${uuid}@${host}:443?security=tls&sni=${host}&type=ws&host=${host}&path=%2Ftrojan#${user}-TROJAN-WS-443`;
  const trojanHu443 = `trojan://${uuid}@${host}:443?security=tls&sni=${host}&type=httpupgrade&host=${host}&path=%2Ftrojan-httpup#${user}-TROJAN-HU-443`;

  return {
    vlessWs80, vlessHu80, vlessWs443, vlessHu443,
    vmessWs80: vmessObj(80, "", "ws", "/vmess", `${user}-VMESS-WS-80`),
    vmessHu80: vmessObj(80, "", "httpupgrade", "/vmess-httpup", `${user}-VMESS-HU-80`),
    vmessWs443: vmessObj(443, "tls", "ws", "/vmess", `${user}-VMESS-WS-443`),
    vmessHu443: vmessObj(443, "tls", "httpupgrade", "/vmess-httpup", `${user}-VMESS-HU-443`),
    trojanWs80, trojanHu80, trojanWs443, trojanHu443
  };
}

async function loadAccounts() {
  const res = await fetch('/api/users?token=' + encodeURIComponent(AUTH_TOKEN), {
    headers: authHeaders()
  });
  if (!res.ok) return;
  const users = await res.json();
  const host = document.getElementById('domain').value || window.location.hostname;
  const box = document.getElementById('accounts');
  box.innerHTML = '';

  users.forEach(u => {
    const L = makeLinks(u.email, u.uuid, host);
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `
      <div class="user-header">
        <span class="user-name">${u.email}</span>
        <div>
          <span class="badge">${host}</span>
          <button class="del-btn" onclick="deleteAccount('${u.uuid}')">Hapus</button>
        </div>
      </div>
      <div class="uuid-text">${u.uuid}</div>
      <div class="proto-title" style="color:#60a5fa">VLESS (Port 80 & 443)</div>
      <div class="grid">
        <button class="copy-btn vless" onclick="copyText('${L.vlessHu80}')">HTTPUp 80</button>
        <button class="copy-btn vless" onclick="copyText('${L.vlessWs80}')">WS 80</button>
        <button class="copy-btn vless" onclick="copyText('${L.vlessHu443}')">HTTPUp 443</button>
        <button class="copy-btn vless" onclick="copyText('${L.vlessWs443}')">WS 443</button>
      </div>
      <div class="proto-title" style="color:#c084fc">VMess (Port 80 & 443)</div>
      <div class="grid">
        <button class="copy-btn vmess" onclick="copyText('${L.vmessHu80}')">HTTPUp 80</button>
        <button class="copy-btn vmess" onclick="copyText('${L.vmessWs80}')">WS 80</button>
        <button class="copy-btn vmess" onclick="copyText('${L.vmessHu443}')">HTTPUp 443</button>
        <button class="copy-btn vmess" onclick="copyText('${L.vmessWs443}')">WS 443</button>
      </div>
      <div class="proto-title" style="color:#fb923c">Trojan (Port 80 & 443)</div>
      <div class="grid">
        <button class="copy-btn trojan" onclick="copyText('${L.trojanHu80}')">HTTPUp 80</button>
        <button class="copy-btn trojan" onclick="copyText('${L.trojanWs80}')">WS 80</button>
        <button class="copy-btn trojan" onclick="copyText('${L.trojanHu443}')">HTTPUp 443</button>
        <button class="copy-btn trojan" onclick="copyText('${L.trojanWs443}')">WS 443</button>
      </div>
    `;
    box.appendChild(card);
  });
}

async function createAccount() {
  const email = document.getElementById('username').value.trim() || ('user-' + Math.floor(Math.random()*1000));
  await fetch('/api/create?token=' + encodeURIComponent(AUTH_TOKEN), {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ email })
  });
  document.getElementById('username').value = '';
  showToast('Akun dibuat & layanan dimuat ulang!');
  loadAccounts();
}

async function deleteAccount(targetUuid) {
  await fetch('/api/delete?token=' + encodeURIComponent(AUTH_TOKEN), {
    method: 'POST',
    headers: authHeaders(),
    body: JSON.stringify({ uuid: targetUuid })
  });
  showToast('Akun dihapus!');
  loadAccounts();
}

loadAccounts();
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send(self, code, body, content_type="application/json"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _is_authorized(self, parsed_url):
        query_token = parse_qs(parsed_url.query).get("token", [""])[0]
        auth_header = self.headers.get("Authorization", "")
        bearer_token = auth_header.replace("Bearer ", "", 1).strip() if auth_header.startswith("Bearer ") else ""
        return (query_token == ADMIN_TOKEN) or (bearer_token == ADMIN_TOKEN)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._send(200, json.dumps({"status": "ok", "service": "active"}))
        elif path == PANEL_PATH:
            if not self._is_authorized(parsed):
                self._send(401, json.dumps({"error": "unauthorized"}))
                return
            self._send(200, HTML_PAGE, "text/html; charset=utf-8")
        elif path == "/api/users":
            if not self._is_authorized(parsed):
                self._send(401, json.dumps({"error": "unauthorized"}))
                return
            self._send(200, json.dumps(get_users()))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if not self._is_authorized(parsed):
            self._send(401, json.dumps({"error": "unauthorized"}))
            return

        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        cfg = load_config()

        if path == "/api/create":
            new_uuid = str(uuid.uuid4())
            email = payload.get("email", "user")
            for ib in cfg.get("inbounds", []):
                if ib["protocol"] == "trojan":
                    ib["settings"]["clients"].append({"password": new_uuid, "email": email})
                else:
                    ib["settings"]["clients"].append({"id": new_uuid, "email": email})
            save_and_reload(cfg)
            self._send(200, json.dumps({"status": "ok", "uuid": new_uuid}))
        elif path == "/api/delete":
            target = payload.get("uuid", "")
            for ib in cfg.get("inbounds", []):
                ib["settings"]["clients"] = [
                    c for c in ib["settings"]["clients"]
                    if c.get("id") != target and c.get("password") != target
                ]
            save_and_reload(cfg)
            self._send(200, json.dumps({"status": "deleted"}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", APP_PORT), Handler)
    server.serve_forever()
