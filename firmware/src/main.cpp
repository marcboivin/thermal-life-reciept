#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <ESPmDNS.h>

// XIAO ESP32-C3: D6 = GPIO21 (TX -> printer RX), D7 = GPIO20 (RX <- printer TX via divider)
static const int PRINTER_TX = 21;
static const int PRINTER_RX = 20;
static const uint32_t PRINTER_BAUD = 9600;

static const char* AP_SSID = "Life Receit";
static const char* AP_PASS = "4188085980";   // also the admin password (user: admin)
static const char* ADMIN_USER = "admin";
static const size_t MAX_TEXT = 2000;

WebServer server(80);
Preferences prefs;
String staSsid, staPass, apiKey;

// Latin-1 0xC0..0xFF -> CP850
static const uint8_t CP850_HI[64] = {
  0xB7,0xB5,0xB6,0xC7,0x8E,0x8F,0x92,0x80,0xD4,0x90,0xD2,0xD3,0xDE,0xD6,0xD7,0xD8,
  0xD1,0xA5,0xE3,0xE0,0xE2,0xE5,0x99,0x9E,0x9D,0xEB,0xE9,0xEA,0x9A,0xED,0xE8,0xE1,
  0x85,0xA0,0x83,0xC6,0x84,0x86,0x91,0x87,0x8A,0x82,0x88,0x89,0x8D,0xA1,0x8C,0x8B,
  0xD0,0xA4,0x95,0xA2,0x93,0xE4,0x94,0xF6,0x9B,0x97,0xA3,0x96,0x81,0xEC,0xE7,0x98};

String toCp850(const String& in) {
  String out;
  out.reserve(in.length());
  size_t i = 0, n = in.length();
  while (i < n) {
    uint8_t c = in[i];
    if (c < 0x80) {
      if (c == '\r') { i++; continue; }
      out += (char)c; i++;
    } else if ((c & 0xE0) == 0xC0 && i + 1 < n) {
      uint16_t cp = ((c & 0x1F) << 6) | (in[i + 1] & 0x3F);
      if (cp >= 0xC0 && cp <= 0xFF) out += (char)CP850_HI[cp - 0xC0];
      else if (cp == 0xAB) out += (char)0xAE;
      else if (cp == 0xBB) out += (char)0xAF;
      else if (cp == 0xB0) out += (char)0xF8;
      else if (cp == 0xBF) out += (char)0xA8;
      else if (cp == 0xA1) out += (char)0xAD;
      else out += '?';
      i += 2;
    } else if ((c & 0xF0) == 0xE0 && i + 2 < n) {
      uint8_t b1 = in[i + 1], b2 = in[i + 2];
      if (c == 0xE2 && b1 == 0x80) {
        if (b2 == 0x98 || b2 == 0x99) out += '\'';
        else if (b2 == 0x9C || b2 == 0x9D) out += '"';
        else if (b2 == 0x93 || b2 == 0x94) out += '-';
        else if (b2 == 0xA6) out += "...";
        else out += '?';
      } else out += '?';
      i += 3;
    } else if ((c & 0xF8) == 0xF0) {
      out += '?';
      i += 4;
    } else if (c >= 0xC0) {
      // stray Latin-1 byte (client did not send UTF-8)
      out += (char)CP850_HI[c - 0xC0];
      i++;
    } else {
      out += '?';
      i += ((c & 0xF8) == 0xF0) ? 4 : 1;
    }
  }
  return out;
}

void printText(const String& text) {
  String data = toCp850(text);
  Serial1.write(0x1B); Serial1.write('@');
  Serial1.write(0x1B); Serial1.write('t'); Serial1.write(2);   // code page 850
  size_t start = 0;
  while (start <= data.length()) {
    int nl = data.indexOf('\n', start);
    String line = (nl < 0) ? data.substring(start) : data.substring(start, nl);
    Serial1.print(line);
    Serial1.write('\n');
    delay(60);   // no flow control wired: pace lines so the printer buffer does not overflow
    if (nl < 0) break;
    start = nl + 1;
  }
  Serial1.write(0x1B); Serial1.write('d'); Serial1.write(3);
  Serial1.flush();
}

String esc(const String& s) {
  String o;
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c == '&') o += "&amp;"; else if (c == '<') o += "&lt;";
    else if (c == '>') o += "&gt;"; else if (c == '"') o += "&quot;";
    else o += c;
  }
  return o;
}

const char STYLE[] PROGMEM =
  "<meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
  "<style>body{font-family:system-ui,sans-serif;max-width:560px;margin:1.5em auto;padding:0 1em;background:#fafafa}"
  "h1{font-size:1.4em}textarea,input,select,button{width:100%;box-sizing:border-box;padding:.6em;margin:.3em 0;font-size:1em}"
  "button{background:#222;color:#fff;border:0;border-radius:6px}.msg{background:#e6f4ea;padding:.6em;border-radius:6px}"
  "small{color:#666}nav a{margin-right:1em}</style>";

String page(const String& title, const String& body) {
  return "<!doctype html><html><head><title>" + title + "</title>" + FPSTR(STYLE) +
         "</head><body><nav><a href='/'>Print</a><a href='/admin'>Admin</a></nav><h1>" + title + "</h1>" + body + "</body></html>";
}

bool needAdmin() {
  if (!server.authenticate(ADMIN_USER, AP_PASS)) {
    server.requestAuthentication(BASIC_AUTH, "Life Receit admin");
    return true;
  }
  return false;
}

void handleRoot() {
  String msg = server.hasArg("ok") ? "<p class=msg>Sent to printer.</p>" : "";
  server.send(200, "text/html", page("Life Receit",
    msg + "<form method=post action=/print><textarea name=text rows=10 placeholder='Text to print' maxlength=2000 required></textarea>"
    "<button>Print</button></form>"));
}

void handlePrint() {
  String t = server.arg("text");
  if (t.length() == 0 || t.length() > MAX_TEXT) { server.send(400, "text/plain", "Empty or too long text"); return; }
  printText(t);
  server.sendHeader("Location", "/?ok=1");
  server.send(303);
}

bool keyOk() {
  if (apiKey.length() == 0) return false;
  String k = server.header("X-API-Key");
  if (k.length() == 0) k = server.arg("key");
  if (k.length() != apiKey.length()) return false;
  uint8_t diff = 0;
  for (size_t i = 0; i < k.length(); i++) diff |= k[i] ^ apiKey[i];
  return diff == 0;
}

void handleApiPrint() {
  if (apiKey.length() == 0) { server.send(403, "text/plain", "API disabled: no key configured\n"); return; }
  if (!keyOk()) { server.send(401, "text/plain", "Invalid key\n"); return; }
  String t = server.hasArg("plain") ? server.arg("plain") : server.arg("text");
  if (t.length() == 0 || t.length() > MAX_TEXT) { server.send(400, "text/plain", "Empty or too long text\n"); return; }
  printText(t);
  server.send(200, "text/plain", "OK\n");
}

void handleAdmin() {
  if (needAdmin()) return;
  String sta = (WiFi.status() == WL_CONNECTED)
    ? "Connected to <b>" + esc(WiFi.SSID()) + "</b>, IP " + WiFi.localIP().toString() + " (http://receipt.local)"
    : (staSsid.length() ? "Not connected (saved: " + esc(staSsid) + ")" : "No Wi-Fi configured");
  String msg = server.hasArg("ok") ? "<p class=msg>Saved.</p>" : "";
  String b = msg +
    "<p>" + sta + "</p>"
    "<form method=post action=/admin/save>"
    "<h3>Wi-Fi client</h3>"
    "<select id=nets onchange=\"ssid.value=this.value\"><option value=''>Scan results...</option></select>"
    "<button type=button onclick=scan()>Scan networks</button>"
    "<input id=ssid name=ssid placeholder='SSID (blank = forget)' value='" + esc(staSsid) + "'>"
    "<input name=pass type=password placeholder='Wi-Fi password (blank = keep current)'>"
    "<h3>API key</h3>"
    "<input id=key name=key placeholder='API key (blank = API disabled)' value='" + esc(apiKey) + "'>"
    "<button type=button onclick=gen()>Generate random key</button>"
    "<button>Save</button></form>"
    "<p><small>POST text to <code>/api/print</code> with header <code>X-API-Key</code>, e.g.<br>"
    "<code>curl -X POST -H \"X-API-Key: KEY\" --data-binary \"Hello\" http://receipt.local/api/print</code></small></p>"
    "<script>"
    "function gen(){var a=new Uint8Array(12);crypto.getRandomValues(a);key.value=[...a].map(x=>x.toString(16).padStart(2,'0')).join('')}"
    "function scan(){nets.innerHTML='<option>Scanning...</option>';fetch('/admin/scan').then(r=>r.json()).then(l=>{"
    "nets.innerHTML='<option value=\"\">Select network</option>'+l.map(n=>'<option value=\"'+n.s.replace(/\"/g,'&quot;')+'\">'+n.s+' ('+n.r+' dBm)</option>').join('')})}"
    "</script>";
  server.send(200, "text/html", page("Admin", b));
}

void handleScan() {
  if (needAdmin()) return;
  int n = WiFi.scanNetworks();
  String j = "[";
  for (int i = 0; i < n; i++) {
    if (i) j += ",";
    String s = WiFi.SSID(i);
    s.replace("\\", "\\\\"); s.replace("\"", "\\\"");
    j += "{\"s\":\"" + s + "\",\"r\":" + String(WiFi.RSSI(i)) + "}";
  }
  j += "]";
  WiFi.scanDelete();
  server.send(200, "application/json", j);
}

void connectSta() {
  WiFi.disconnect();
  if (staSsid.length()) WiFi.begin(staSsid.c_str(), staPass.c_str());
}

void handleSave() {
  if (needAdmin()) return;
  staSsid = server.arg("ssid");
  if (server.arg("pass").length() || staSsid.length() == 0) staPass = server.arg("pass");
  apiKey = server.arg("key");
  prefs.putString("ssid", staSsid);
  prefs.putString("pass", staPass);
  prefs.putString("key", apiKey);
  connectSta();
  server.sendHeader("Location", "/admin?ok=1");
  server.send(303);
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(PRINTER_BAUD, SERIAL_8N1, PRINTER_RX, PRINTER_TX);

  prefs.begin("receipt", false);
  staSsid = prefs.getString("ssid", "");
  staPass = prefs.getString("pass", "");
  apiKey = prefs.getString("key", "");

  WiFi.mode(WIFI_AP_STA);
  WiFi.softAP(AP_SSID, AP_PASS);
  WiFi.setAutoReconnect(true);
  connectSta();
  MDNS.begin("receipt");

  const char* hdrs[] = {"X-API-Key"};
  server.collectHeaders(hdrs, 1);
  server.on("/", HTTP_GET, handleRoot);
  server.on("/print", HTTP_POST, handlePrint);
  server.on("/api/print", HTTP_ANY, handleApiPrint);
  server.on("/admin", HTTP_GET, handleAdmin);
  server.on("/admin/scan", HTTP_GET, handleScan);
  server.on("/admin/save", HTTP_POST, handleSave);
  server.begin();

  Serial.printf("AP '%s' up at %s\n", AP_SSID, WiFi.softAPIP().toString().c_str());
}

void loop() {
  server.handleClient();
  static uint32_t last = 0;
  if (millis() - last > 10000) {
    last = millis();
    Serial.printf("STA status=%d ip=%s\n", WiFi.status(), WiFi.localIP().toString().c_str());
  }
}
