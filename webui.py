#!/usr/bin/env python3
import base64
import datetime
import hashlib
import hmac
import html
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


PAGE_STYLE = """
:root{color-scheme:light;--navy:#17365d;--blue:#0969da;--blue-dark:#0757b4;--bg:#f4f7fb;--line:#dce3ec;--muted:#64748b;--white:#fff;--shadow:0 10px 30px rgba(23,54,93,.08)}
*{box-sizing:border-box}
body{font:15px/1.5 Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0;background:var(--bg);color:#17202a}
.shell{max-width:1080px;margin:0 auto;padding:0 24px 48px}
.hero{display:flex;align-items:center;justify-content:space-between;gap:24px;padding:32px 0 24px}
.brand{display:flex;align-items:center;gap:14px}.logo{display:grid;place-items:center;width:48px;height:48px;border-radius:14px;background:linear-gradient(145deg,#1f7ae0,#123f79);color:#fff;font-size:25px;box-shadow:0 8px 20px rgba(9,105,218,.24)}
h1,h2,h3{color:var(--navy);margin:0}h1{font-size:28px;letter-spacing:-.03em}h2{font-size:19px}h3{font-size:16px}
.subtitle,.muted{color:var(--muted);margin:2px 0 0;font-size:14px}
.status{display:inline-flex;align-items:center;gap:8px;border:1px solid #b7e3cd;background:#edfbf3;color:#176b3a;border-radius:999px;padding:7px 12px;font-size:13px;font-weight:700;white-space:nowrap}.dot{width:8px;height:8px;border-radius:50%;background:#20a464;box-shadow:0 0 0 4px rgba(32,164,100,.12)}
.panel{background:var(--white);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);margin:0 0 20px;overflow:hidden}
.panel-head{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:20px 24px;border-bottom:1px solid var(--line)}
.panel-body{padding:24px}
fieldset{border:0;padding:0;margin:0}.section+.section{margin-top:28px;padding-top:24px;border-top:1px solid var(--line)}
.section-title{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px 20px}
.field label,.toggle-copy strong{display:block;font-size:13px;font-weight:700;color:#344256;margin-bottom:6px}
input,select,button{font:inherit}
input:not([type=checkbox]),select{width:100%;padding:10px 12px;border:1px solid #bdc8d6;border-radius:8px;background:#fff;color:#17202a;outline:none;transition:border .15s,box-shadow .15s}
input:focus,select:focus{border-color:var(--blue);box-shadow:0 0 0 3px rgba(9,105,218,.12)}
.toggle{display:flex;align-items:center;justify-content:space-between;gap:20px;padding:16px 18px;border:1px solid var(--line);border-radius:10px;background:#f9fbfd;margin-bottom:24px}
.toggle-copy{line-height:1.35}.toggle-copy strong{margin:0}.toggle-copy span{font-size:13px;color:var(--muted)}
.switch{position:relative;display:inline-block;width:46px;height:26px;flex:0 0 auto}.switch input{position:absolute;opacity:0;width:1px;height:1px}.slider{position:absolute;inset:0;background:#c5ced8;border-radius:99px;cursor:pointer;transition:.2s}.slider:before{content:"";position:absolute;width:20px;height:20px;left:3px;top:3px;background:#fff;border-radius:50%;box-shadow:0 1px 4px rgba(0,0,0,.25);transition:.2s}.switch input:checked+.slider{background:var(--blue)}.switch input:checked+.slider:before{transform:translateX(20px)}.switch input:focus-visible+.slider{box-shadow:0 0 0 3px rgba(9,105,218,.22)}
button{display:inline-flex;align-items:center;justify-content:center;min-height:40px;background:var(--blue);color:#fff;border:0;border-radius:8px;padding:9px 15px;cursor:pointer;font-weight:700;box-shadow:0 2px 6px rgba(9,105,218,.18);transition:background .15s,transform .15s}button:hover{background:var(--blue-dark)}button:active{transform:translateY(1px)}
.button-secondary{background:#eef3f8;color:#294361;box-shadow:none;border:1px solid var(--line)}.button-secondary:hover{background:#e3ebf3}
.form-footer{display:flex;align-items:center;justify-content:flex-end;margin-top:24px;padding-top:20px;border-top:1px solid var(--line)}
.actions{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px}.actions form{margin:0}.actions button{width:100%;height:100%}
.notice{white-space:pre-wrap;border:1px solid #b8d9ff;border-radius:10px;background:#eef7ff;color:#164b7a;padding:14px 16px;margin-bottom:20px}
.error{background:#fff1f1;border-color:#f0b8b8;color:#8e2525}
pre{margin:0;padding:16px;border:1px solid var(--line);border-radius:9px;background:#0f172a;color:#dbeafe;font:12px/1.55 ui-monospace,SFMono-Regular,Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;max-height:360px;overflow:auto}
.details-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
footer{text-align:right;color:var(--muted);font-size:12px;margin-top:6px}
@media(max-width:800px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.actions{grid-template-columns:repeat(2,minmax(0,1fr))}.details-grid{grid-template-columns:1fr}.hero{align-items:flex-start}.status{margin-top:4px}}
@media(max-width:540px){.shell{padding:0 14px 32px}.hero{padding:22px 0 18px}.hero .status{display:none}h1{font-size:24px}.panel-head,.panel-body{padding:18px}.grid{grid-template-columns:1fr}.actions{grid-template-columns:1fr}.toggle{align-items:flex-start}.form-footer button{width:100%}}
"""


class StarMeteoWebServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address, config_path, callbacks):
        self.config_path = config_path
        self.callbacks = callbacks
        super().__init__(address, StarMeteoRequestHandler)


class StarMeteoRequestHandler(BaseHTTPRequestHandler):
    server_version = "StarMeteo/2"
    sys_version = ""

    def log_message(self, fmt, *args):
        self.server.callbacks["log"]("%s - %s", self.address_string(), fmt % args)

    def do_GET(self):
        if not self._authenticated():
            self._request_authentication()
            return
        try:
            config = self.server.callbacks["load"](self.server.config_path)
            self._send_html(self._page(config))
        except Exception as exc:
            self._send_html(self._page_error(exc), 500)

    def do_POST(self):
        if not self._authenticated():
            self._request_authentication()
            return
        if not self._same_origin():
            self._send_html(self._page_error("Origine de la requête invalide."), 403)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 65536:
                self._send_html(self._page_error("Formulaire trop volumineux."), 413)
                return
            values = parse_qs(
                self.rfile.read(length).decode("utf-8"),
                keep_blank_values=True,
            )
            path = urlparse(self.path).path
            result = None
            error = None
            if path == "/config":
                result = self._save_config(values)
            elif path in ("/preview/time", "/preview/forecast"):
                frame_type = path.rsplit("/", 1)[-1]
                result = self._run_transmission(frame_type, dry_run=True)
            elif path in (
                "/transmit/time",
                "/transmit/forecast",
                "/transmit/both",
            ):
                frame_type = path.rsplit("/", 1)[-1]
                result = self._run_transmission(frame_type, dry_run=False)
            else:
                self._send_html(self._page_error("Action inconnue."), 404)
                return
            config = self.server.callbacks["load"](self.server.config_path)
            self._send_html(self._page(config, result, error))
        except Exception as exc:
            try:
                config = self.server.callbacks["load"](self.server.config_path)
                self._send_html(self._page(config, error=exc), 400)
            except Exception:
                self._send_html(self._page_error(exc), 500)

    def _authenticated(self):
        try:
            config = self.server.callbacks["load"](self.server.config_path)
            expected = "{}:{}".format(
                config["http"]["username"], config["http"]["password"]
            ).encode("utf-8")
            supplied = self.headers.get("Authorization", "")
            if not supplied.startswith("Basic "):
                return False
            decoded = base64.b64decode(supplied[6:], validate=True)
            expected_digest = hashlib.sha256(expected).digest()
            supplied_digest = hashlib.sha256(decoded).digest()
            return hmac.compare_digest(expected_digest, supplied_digest)
        except (KeyError, ValueError):
            return False

    def _request_authentication(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="StarMeteo", charset="UTF-8"')
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", "0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()

    def _same_origin(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True
        return urlparse(origin).netloc == self.headers.get("Host")

    def _send_html(self, body, status=200):
        encoded = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; base-uri 'none'",
        )
        self.end_headers()
        self.wfile.write(encoded)

    @staticmethod
    def _value(values, name):
        return values.get(name, [""])[0].strip()

    def _save_config(self, values):
        config = self.server.callbacks["load"](self.server.config_path)
        config["enabled"] = values.get("enabled", ["off"])[0] == "on"
        config["location"].update({
            "latitude": float(self._value(values, "latitude")),
            "longitude": float(self._value(values, "longitude")),
            "timezone": self._value(values, "timezone"),
            "model": self._value(values, "model"),
        })
        config["schedule"].update({
            "time": self._value(values, "schedule_time"),
            "forecast": self._value(values, "schedule_forecast"),
            "pause_seconds": int(self._value(values, "pause_seconds")),
        })
        config["station"].update({
            "area_id": int(self._value(values, "area_id")),
            "frequency_hz": int(self._value(values, "frequency_hz")),
            "baud_rate": int(self._value(values, "baud_rate")),
            "time_repeats": int(self._value(values, "time_repeats")),
            "forecast_repeats": int(self._value(values, "forecast_repeats")),
        })
        self.server.callbacks["save"](config, self.server.config_path)
        return "Configuration enregistrée."

    def _run_transmission(self, frame_type, dry_run):
        config = self.server.callbacks["load"](self.server.config_path)
        frame_types = (
            ("time", "forecast") if frame_type == "both" else (frame_type,)
        )
        self.server.callbacks["set_timezone"](config["location"]["timezone"])
        lock = None
        if not dry_run:
            lock = self.server.callbacks["lock"]()
        if dry_run:
            return self.server.callbacks["preview"](config, frame_types)
        try:
            self.server.callbacks["transmit"](config, frame_types)
        finally:
            if lock is not None:
                lock.close()
        return "Transmission {} terminée.".format(frame_type)

    @staticmethod
    def _escape(value):
        return html.escape(str(value), quote=True)

    def _field(self, label, name, value, input_type="text", attributes=""):
        return (
            '<div class="field"><label for="{name}">{label}</label>'
            '<input id="{name}" name="{name}" type="{type}" value="{value}" {attrs}>'
            '</div>'
        ).format(
            name=self._escape(name),
            label=self._escape(label),
            type=self._escape(input_type),
            value=self._escape(value),
            attrs=attributes,
        )

    def _page(self, config, result=None, error=None):
        location = config["location"]
        schedule = config["schedule"]
        station = config["station"]
        checked = " checked" if config["enabled"] else ""
        message = ""
        if result:
            message = '<div class="notice">{}</div>'.format(self._escape(result))
        if error:
            message = '<div class="notice error">{}</div>'.format(self._escape(error))
        fields = """
<fieldset>
<label class="toggle">
  <span class="toggle-copy"><strong>Émissions automatiques</strong><span>Autoriser le démon à transmettre selon la planification</span></span>
  <span class="switch"><input type="checkbox" name="enabled"{checked}><span class="slider"></span></span>
</label>
<section class="section">
  <div class="section-title"><h3>Localisation et météo</h3></div>
  <div class="grid">{latitude}{longitude}{timezone}{model}</div>
</section>
<section class="section">
  <div class="section-title"><h3>Planification</h3></div>
  <div class="grid">{schedule_time}{schedule_forecast}{pause_seconds}</div>
</section>
<section class="section">
  <div class="section-title"><h3>Station POCSAG</h3></div>
  <div class="grid">{area_id}{frequency_hz}{baud_rate}{time_repeats}{forecast_repeats}</div>
</section>
<div class="form-footer"><button type="submit">Enregistrer les modifications</button></div>
</fieldset>
""".format(
            checked=checked,
            latitude=self._field("Latitude", "latitude", location["latitude"], "number", 'step="any" required'),
            longitude=self._field("Longitude", "longitude", location["longitude"], "number", 'step="any" required'),
            timezone=self._field("Fuseau horaire", "timezone", location["timezone"]),
            model=self._field("Modèle Open-Meteo", "model", location["model"]),
            schedule_time=self._field("Cron trame horaire", "schedule_time", schedule["time"]),
            schedule_forecast=self._field("Cron prévisions", "schedule_forecast", schedule["forecast"]),
            pause_seconds=self._field("Pause entre trames (secondes)", "pause_seconds", schedule["pause_seconds"], "number", 'min="0" max="300" required'),
            area_id=self._field("Identifiant zone", "area_id", station["area_id"], "number", 'min="1" max="127" required'),
            frequency_hz=self._field("Fréquence (Hz)", "frequency_hz", station["frequency_hz"], "number", 'min="50000" max="1500000000" required'),
            baud_rate=self._field("Débit POCSAG", "baud_rate", station["baud_rate"], "number", 'min="512" max="2400" required'),
            time_repeats=self._field("Répétitions heure", "time_repeats", station["time_repeats"], "number", 'min="1" max="20" required'),
            forecast_repeats=self._field("Répétitions prévisions", "forecast_repeats", station["forecast_repeats"], "number", 'min="1" max="20" required'),
        )
        actions = "".join(
            '<form method="post" action="{path}"><button type="submit">{label}</button></form>'.format(
                path=path, label=label
            )
            for path, label in (
                ("/preview/time", "Prévisualiser l'heure"),
                ("/preview/forecast", "Prévisualiser les prévisions"),
                ("/transmit/time", "Émettre l'heure"),
                ("/transmit/forecast", "Émettre les prévisions"),
                ("/transmit/both", "Tout émettre"),
            )
        )
        last_log = self.server.callbacks["last_log"](config)
        service_status = self.server.callbacks["service_status"](config)
        return """<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>StarMeteo V2</title><style>{style}</style></head>
<body><main class="shell">
<header class="hero">
  <div class="brand"><div class="logo">☀</div><div><h1>StarMeteo V2</h1><p class="subtitle">Configuration et pilotage de la station</p></div></div>
  <div class="status"><span class="dot"></span>Serveur actif</div>
</header>
{message}
<section class="panel">
  <div class="panel-head"><div><h2>Configuration</h2><p class="subtitle">Les paramètres HTTP restent gérés depuis la TUI.</p></div></div>
  <form class="panel-body" method="post" action="/config">{fields}</form>
</section>
<section class="panel">
  <div class="panel-head"><div><h2>Actions rapides</h2><p class="subtitle">Prévisualiser les trames ou déclencher une émission</p></div></div>
  <div class="panel-body"><div class="actions">{actions}</div></div>
</section>
<div class="details-grid">
  <section class="panel"><div class="panel-head"><h2>État du service</h2></div><div class="panel-body"><pre>{status}</pre></div></section>
  <section class="panel"><div class="panel-head"><h2>Dernière transmission</h2></div><div class="panel-body"><pre>{log}</pre></div></section>
</div>
<footer class="muted">Mis à jour le {updated}</footer>
</main></body></html>""".format(
            style=PAGE_STYLE,
            message=message,
            fields=fields,
            actions=actions,
            status=self._escape(service_status),
            log=self._escape(last_log),
            updated=self._escape(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )

    def _page_error(self, error):
        return """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<title>StarMeteo V2</title><style>{}</style></head><body>
<h1>StarMeteo V2</h1><div class="notice error">{}</div></body></html>""".format(
            PAGE_STYLE, self._escape(error)
        )


class WebServerController(object):
    def __init__(self, config_path, callbacks):
        self.config_path = config_path
        self.callbacks = callbacks
        self.server = None
        self.thread = None
        self.signature = None

    def update(self, config):
        http = config["http"]
        signature = (
            bool(http["enabled"]),
            int(http["port"]),
            http["username"],
            http["password"],
        )
        if signature == self.signature:
            return
        self.stop()
        self.signature = signature
        if not http["enabled"]:
            self.callbacks["log"]("Serveur HTTP désactivé")
            return
        self.server = StarMeteoWebServer(
            ("0.0.0.0", http["port"]), self.config_path, self.callbacks
        )
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            name="starmeteo-http",
            daemon=True,
        )
        self.thread.start()
        self.callbacks["log"](
            "Serveur HTTP démarré sur le port %s", http["port"]
        )

    def stop(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
            if self.thread is not None:
                self.thread.join(timeout=5)
        self.server = None
        self.thread = None
