"""MarketNexus — single-instance, SQLite-backed acquisition and CRM."""
import csv
from html import escape
import hashlib
import hmac
import io
import json
import mimetypes
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import time
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parent
DB = Path(os.getenv("DATABASE_PATH", str(ROOT / "data" / "marketnexus.sqlite3")))
PORT = int(os.getenv("PORT", "8080"))
BASE_URL = os.getenv("BASE_URL", f"http://localhost:{PORT}").rstrip("/")
PASSWORD = os.getenv("ADMIN_PASSWORD", "")
CONTROLLER = os.getenv("CONTROLLER_NAME", "")
CONTACT = os.getenv("PRIVACY_EMAIL", "laboratoriodexito77@gmail.com")
LIVE = os.getenv("ENABLE_CAPTURE", "false").lower() == "true" and bool(CONTROLLER)
SECURE = BASE_URL.startswith("https://")
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
EMAIL_ENABLED = os.getenv("ENABLE_EMAIL", "false").lower() == "true" and bool(SMTP_HOST and SMTP_USER and SMTP_PASSWORD and SECURE and LIVE)
EVENT_KEY=os.getenv("EVENT_KEY","")

def event_ready():
    if EMAIL_ENABLED: return True
    if not (LIVE and SECURE and len(EVENT_KEY)>=32): return False
    with db() as c:
        row=c.execute("SELECT stamp FROM worker_health WHERE id=1").fetchone()
        return bool(row and time.time()-row[0]<1800)

LANGS = {"es", "en", "pt"}
TOPICS = {"investments", "forex", "stocks", "options", "automation", "technical", "brand", "business"}
STAGES = {"new", "engaged", "requested", "closed", "archived"}
SESSIONS = {}
RATE = defaultdict(list)

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

class ManagedConnection(sqlite3.Connection):
    def __exit__(self, *args):
        try:
            return super().__exit__(*args)
        finally:
            self.close()

def db():
    DB.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB, timeout=10, factory=ManagedConnection)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c

def init():
    with db() as c:
        c.executescript("""
        PRAGMA journal_mode=DELETE;
        CREATE TABLE IF NOT EXISTS admin_access(
            id INTEGER PRIMARY KEY CHECK(id=1), salt BLOB NOT NULL, verifier BLOB NOT NULL,
            rounds INTEGER NOT NULL, generation INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS leads (
            id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE COLLATE NOCASE, name TEXT NOT NULL,
            country TEXT NOT NULL, lang TEXT NOT NULL, experience TEXT NOT NULL,
            topics TEXT NOT NULL, source TEXT NOT NULL, campaign TEXT NOT NULL,
            consent INTEGER NOT NULL, email_optin INTEGER NOT NULL,
            consent_at TEXT NOT NULL, consent_version TEXT NOT NULL,
            score INTEGER NOT NULL, stage TEXT NOT NULL DEFAULT 'new',
            created TEXT NOT NULL, updated TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '',
            unsubscribe_token TEXT NOT NULL UNIQUE, confirmed INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS worker_health(id INTEGER PRIMARY KEY, stamp REAL);
        CREATE TABLE IF NOT EXISTS webinar(
            lead_id TEXT PRIMARY KEY REFERENCES leads(id) ON DELETE CASCADE,
            token TEXT UNIQUE NOT NULL, registered TEXT NOT NULL, verified TEXT,
            source TEXT, campaign TEXT, interests TEXT, policy TEXT);
        CREATE TABLE IF NOT EXISTS whatsapp(
            lead_id TEXT PRIMARY KEY REFERENCES webinar(lead_id) ON DELETE CASCADE,
            stage TEXT NOT NULL, updated TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS event_settings(id INTEGER PRIMARY KEY, starts TEXT, room TEXT);
        CREATE TABLE IF NOT EXISTS suppressed(email_hash TEXT PRIMARY KEY, created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS outbox(
            id INTEGER PRIMARY KEY, lead_id TEXT NOT NULL REFERENCES leads(id) ON DELETE CASCADE,
            kind TEXT NOT NULL, due TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending',
            updated TEXT NOT NULL, UNIQUE(lead_id,kind)
        );
        CREATE TABLE IF NOT EXISTS campaign_items(channel TEXT,day INTEGER,content_id INTEGER UNIQUE REFERENCES content(id) ON DELETE CASCADE,PRIMARY KEY(channel,day));
        CREATE TABLE IF NOT EXISTS content(
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, channel TEXT NOT NULL,
            lang TEXT NOT NULL, body TEXT NOT NULL, date TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'draft'
        );
        """)

BOLSA_TOPICS = [
  [
    "¿Qué compras con una acción?",
    "Una acción representa una parte de una empresa. Tener el 10 % de sus acciones iguales no significa recibir el 10 % de sus ventas."
  ],
  [
    "¿Una acción de 5 es más barata?",
    "Mil acciones a 5 suman 5.000. Cincuenta a 50 suman 2.500. ¿Cuál empresa tiene mayor capitalización?"
  ],
  [
    "¿Cuándo se cierra una operación?",
    "Si el vendedor pide 101 y el comprador ofrece 99, ¿qué tendría que pasar para cerrar la operación?"
  ],
  [
    "¿Bajar y subir un 10 % te deja igual?",
    "Una caída del 10 % seguida de una subida del 10 % convierte 100 en 99. ¿Cuánto falta para recuperarse?"
  ],
  [
    "¿Cómo se lee el par EUR/USD?",
    "Si el euro pasa de 1,10 a 1,15 dólares, ¿cuánto cuestan ahora 100 euros antes de comisiones?"
  ],
  [
    "¿Por qué empiezas con una diferencia?",
    "Comprar a 101 y vender al instante a 100 deja una diferencia de una unidad. Esa diferencia se llama spread."
  ],
  [
    "¿Accionista o prestamista?",
    "Una acción representa propiedad y un bono representa deuda. ¿Conocías la diferencia?"
  ],
  [
    "¿Acertar 8 de 10 es suficiente?",
    "Ocho ganancias de 1 y dos pérdidas de 5 dejan un saldo de −2 antes de costos. ¿Qué dato pedirías al evaluar una señal?"
  ],
  [
    "¿Cómo evaluar una estrategia?",
    "Entrada, salida y riesgo. ¿Cuál de estas tres reglas te parece más difícil de definir en una simulación?"
  ],
  [
    "¿Qué puede hacer un robot de trading?",
    "Una alerta te informa. Una orden puede abrir una posición. Revisa los permisos antes de conectar un robot."
  ],
  [
    "¿La IA puede leer un gráfico sin fechas?",
    "Si faltan las fechas en el gráfico, ¿cómo podría una IA saber cuánto duró una tendencia?"
  ],
  [
    "¿Cuánto cayó desde su punto más alto?",
    "Pasar de 100 a 120 y luego a 90 implica una pérdida del 10 % desde el inicio y del 25 % desde el máximo."
  ],
  [
    "¿Tu estrategia aprendió el pasado de memoria?",
    "Prueba una estrategia en un periodo distinto del que usaste para ajustarla. ¿Cómo cambian los resultados?"
  ],
  [
    "Aprende a invertir en la Bolsa de Valores desde cero",
    "Con o sin experiencia previa, descubre cómo funcionan las acciones, las señales y la gestión del riesgo."
  ]
]

def prepare_campaign(start,channels):
    first=datetime.strptime(start,"%Y-%m-%d").date()
    allowed=("Instagram","TikTok","YouTube","Facebook")
    if not isinstance(channels,list) or not channels or any(ch not in allowed for ch in channels):
        raise ValueError()
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("CREATE TABLE IF NOT EXISTS campaign_items(channel TEXT,day INTEGER,content_id INTEGER UNIQUE REFERENCES content(id) ON DELETE CASCADE,PRIMARY KEY(channel,day))")
        added=0
        for day,(title,body) in enumerate(BOLSA_TOPICS,1):
            for ch in allowed:
                if ch not in channels or c.execute("SELECT 1 FROM campaign_items WHERE channel=? AND day=?",(ch,day)).fetchone(): continue
                line=title+"\n\n"+body+"\n\nMasterclass gratuita en vivo de MarketNexus. "
                if ch=="Facebook":
                    line+="Reserva tu cupo aquí "+BASE_URL+"/masterclass?utm_source=facebook&utm_campaign=bolsa_%02d"%day
                else:
                    line+="Reserva tu cupo en el enlace del perfil."
                line+="\n\nContenido educativo. Invertir implica riesgo de pérdida. #BolsaDeValores #MarketNexus"
                date=(first+timedelta(days=day-1)).isoformat()
                item=c.execute("INSERT INTO content(title,channel,lang,body,date,status) VALUES(?,?,'es',?,?,'draft')",(title,ch,line,date))
                c.execute("INSERT INTO campaign_items VALUES(?,?,?)",(ch,day,item.lastrowid))
                added+=1
    return added

def admin_record(c):
    return c.execute("SELECT * FROM admin_access WHERE id=1").fetchone()

def generation(row):
    return row["generation"] if row else 0

def password_matches(row, supplied):
    if not isinstance(supplied,str) or len(supplied)>1024: return False
    if row is None:
        return len(PASSWORD)>=16 and hmac.compare_digest(supplied.encode(),PASSWORD.encode())
    check=hashlib.pbkdf2_hmac("sha256",supplied.encode(),row["salt"],row["rounds"])
    return hmac.compare_digest(check,row["verifier"])

def store_password(c, password, previous):
    salt=secrets.token_bytes(24)
    rounds=600000
    verifier=hashlib.pbkdf2_hmac("sha256",password.encode(),salt,rounds)
    c.execute("INSERT OR REPLACE INTO admin_access VALUES(1,?,?,?,?)",
              (salt,verifier,rounds,generation(previous)+1))

def score(experience, topics, optin):
    return min(100, {"beginner":10,"intermediate":20,"advanced":30}[experience]+min(40,10*len(topics)) + (20 if optin else 0))

def valid_lead(d):
    if not isinstance(d, dict): raise ValueError("Datos inválidos.")
    email = str(d.get("email","")).strip().lower()
    name = str(d.get("name","")).strip()
    country = str(d.get("country","")).upper()
    lang = d.get("lang")
    experience = d.get("experience")
    topics = d.get("topics")
    if any(x in email for x in ",;") or not re.fullmatch(r"[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+", email) or len(email)>254 or any(ord(ch)<32 for ch in email): raise ValueError("Correo inválido.")
    if not name or len(name)>100 or not re.fullmatch(r"[A-Z]{2}", country) or lang not in LANGS or experience not in {"beginner","intermediate","advanced"}: raise ValueError("Completa los datos requeridos.")
    if not isinstance(topics,list) or not topics or any(t not in TOPICS for t in topics): raise ValueError("Selecciona tus intereses.")
    if d.get("consent") is not True or d.get("adult") is not True: raise ValueError("Se requiere mayoría de edad y autorización de datos.")
    return email,name,country,lang,experience,sorted(set(topics))

def digest(email): return hashlib.sha256(email.encode()).hexdigest()

def capture(d, webinar=False):
    email,name,country,lang,experience,topics = valid_lead(d)
    optin = d.get("email_optin") is True
    stamp = now()
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if c.execute("SELECT 1 FROM suppressed WHERE email_hash=?",(digest(email),)).fetchone(): return
        existing=c.execute("SELECT id FROM leads WHERE email=?",(email,)).fetchone()
        if existing:
            if webinar: enroll(c,existing["id"],stamp,d,topics)
            return
        i=secrets.token_urlsafe(16)
        token=secrets.token_urlsafe(32)
        c.execute("""INSERT INTO leads(id,email,name,country,lang,experience,topics,source,campaign,consent,email_optin,consent_at,consent_version,score,created,updated,unsubscribe_token)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",(i,email,name,country,lang,experience,json.dumps(topics),str(d.get("source","direct"))[:80],str(d.get("campaign",""))[:100],1,int(optin),stamp,"event-v1" if webinar else "2026-12-22/v1",score(experience,topics,optin),stamp,stamp,token))
        if webinar: enroll(c,i,stamp,d,topics)
        if optin:
            c.execute("INSERT INTO outbox(lead_id,kind,due,updated) VALUES(?,?,?,?)",(i,"confirm",stamp,stamp))

def enroll(c,i,stamp,d,topics):
    added=c.execute("INSERT OR IGNORE INTO webinar VALUES(?,?,?,NULL,?,?,?,?)",
        (i,secrets.token_urlsafe(32),stamp,str(d.get("source","direct"))[:80],
        str(d.get("campaign",""))[:100],json.dumps(topics),"masterclass-v1")).rowcount
    if added:
        c.execute("UPDATE leads SET updated=? WHERE id=?",(stamp,i))
        c.execute("INSERT INTO outbox(lead_id,kind,due,updated) VALUES(?,?,?,?)",(i,"event_verify",stamp,stamp))

def request_resend(email):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("CREATE TABLE IF NOT EXISTS resends(lead_id TEXT REFERENCES webinar(lead_id) ON DELETE CASCADE, stamp INTEGER)")
        t=int(time.time())
        c.execute("DELETE FROM resends WHERE stamp<=?",(t-86400,))
        r=c.execute("""SELECT w.lead_id,o.updated FROM webinar w JOIN leads l ON w.lead_id=l.id
          JOIN outbox o ON o.lead_id=l.id WHERE l.email=? AND w.verified IS NULL
          AND o.kind='event_verify' AND o.state='sent'""",(email,)).fetchone()
        if not r or t-datetime.fromisoformat(r["updated"]).timestamp()<120: return
        if c.execute("SELECT COUNT(*) FROM resends WHERE lead_id=?",(r[0],)).fetchone()[0]>=2: return
        c.execute("INSERT INTO resends VALUES(?,?)",(r[0],t))
        c.execute("UPDATE outbox SET state='pending',due=?,updated=? WHERE lead_id=? AND kind='event_verify'",(now(),now(),r[0]))

def schedule(c,i):
    event=c.execute("SELECT * FROM event_settings WHERE id=1").fetchone()
    if not event or event["starts"]<=now(): return
    start=datetime.fromisoformat(event["starts"])
    for kind,hours in [("event_access",0),("event_day",24),("event_hour",1)]:
        due=(start-timedelta(hours=hours)).isoformat(timespec="seconds") if hours else now()
        if hours and due<=now(): continue
        c.execute("INSERT OR IGNORE INTO outbox(lead_id,kind,due,updated) VALUES(?,?,?,?)",(i,kind,due,now()))

def event_preferences(token,action):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT * FROM webinar WHERE token=?",(token,)).fetchone()
        if not row: return False
        i=row["lead_id"]
        if action=="confirm":
            if not row["verified"]:
                c.execute("UPDATE webinar SET verified=? WHERE lead_id=?",(now(),i))
                schedule(c,i)
        elif action=="unsubscribe":
            c.execute("DELETE FROM outbox WHERE lead_id=? AND kind LIKE 'event_%'",(i,))
            c.execute("DELETE FROM webinar WHERE lead_id=?",(i,))
            c.execute("DELETE FROM leads WHERE id=? AND consent_version='event-v1' AND email_optin=0",(i,))
        else: raise ValueError()
        return True

def set_event(d):
    start=datetime.fromisoformat(d["starts"])
    room=d["room"].strip()
    if not start.tzinfo or start<=datetime.now(timezone.utc) or room and not re.fullmatch(r"https://[A-Za-z0-9.-]+/[^\s]+",room): raise ValueError()
    stamp=start.astimezone(timezone.utc).isoformat(timespec="seconds")
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        old=c.execute("SELECT starts,room FROM event_settings WHERE id=1").fetchone()
        if old and tuple(old)==(stamp,room): return
        if old:
            c.execute("UPDATE whatsapp SET stage='requested',updated=? WHERE stage='sent'",(now(),))
            if old["starts"]==stamp:
                c.execute("UPDATE event_settings SET room=? WHERE id=1",(room,))
                return
        c.execute("INSERT OR REPLACE INTO event_settings VALUES(1,?,?)",(stamp,room))
        c.execute("DELETE FROM outbox WHERE kind IN ('event_access','event_hour','event_day')")
        for r in c.execute("SELECT lead_id FROM webinar WHERE verified IS NOT NULL").fetchall(): schedule(c,r[0])

def event_message(r):
    pref=BASE_URL+"/preferences?event=1&token="+r["event_token"]
    if r["kind"]=="event_verify":
        return "MarketNexus | Confirma tu correo para la masterclass de bolsa", "Gracias por inscribirte en «Aprende a invertir en la Bolsa de Valores desde cero». Abre el enlace y pulsa Confirmar. Después, envíanos el mensaje por WhatsApp al +57 310 336 3830 para recibir allí el enlace de la clase en vivo.",pref,pref
    with db() as c: event=c.execute("SELECT * FROM event_settings WHERE id=1").fetchone()
    if not event or event["starts"]<=now(): return None
    when=datetime.fromisoformat(event["starts"]).astimezone(timezone(timedelta(hours=-5))).strftime("%d/%m/%Y a las %H:%M")
    return "MarketNexus | Tu masterclass de bolsa en vivo", "La clase será el "+when+" (hora de Bogotá, UTC−5). Si aún no nos escribiste, solicita el enlace por WhatsApp al +57 310 336 3830.", "https://wa.me/573103363830?text=Hola%2C%20me%20inscrib%C3%AD%20en%20la%20masterclass%20de%20MarketNexus.%20Quiero%20recibir%20el%20enlace%20por%20WhatsApp.",pref

def revoke(token):
    with db() as c:
        row=c.execute("SELECT id,email FROM leads WHERE unsubscribe_token=?",(token,)).fetchone()
        if row:
            c.execute("INSERT OR IGNORE INTO suppressed VALUES(?,?)",(digest(row["email"]),now()))
            c.execute("UPDATE leads SET email_optin=0,confirmed=0,updated=? WHERE id=?",(now(),row["id"]))
            c.execute("UPDATE outbox SET state='cancelled',updated=? WHERE lead_id=? AND kind NOT LIKE 'event_%' AND state IN ('pending','sending')",(now(),row["id"]))

def confirm(token):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        row=c.execute("SELECT id,email_optin,confirmed FROM leads WHERE unsubscribe_token=?",(token,)).fetchone()
        if not row or not row["email_optin"] or row["confirmed"]: return
        c.execute("UPDATE leads SET confirmed=1,updated=? WHERE id=?",(now(),row["id"]))
        for kind,days in [("welcome",0),("risk",2),("journal",5)]:
            due=(datetime.now(timezone.utc)+timedelta(days=days)).isoformat(timespec="seconds")
            c.execute("INSERT OR IGNORE INTO outbox(lead_id,kind,due,updated) VALUES(?,?,?,?)",(row["id"],kind,due,now()))

COPY={
"es":{"confirm":("Confirma tu suscripción","Solicitaste recibir recursos educativos de MarketNexus. Confirma solo si fuiste tú."),"welcome":("Bienvenido a MarketNexus","Explora nuestros recursos educativos gratuitos y el checklist de mercados."),"risk":("Conceptos de gestión de riesgo","Antes de operar, comprende las pérdidas posibles, el apalancamiento, los costos y el riesgo de cada instrumento."),"journal":("Tu diario de aprendizaje","Registra tus hipótesis y revisa tus decisiones sin necesidad de operar con dinero real.")},
"en":{"confirm":("Confirm your subscription","You requested educational resources from MarketNexus. Confirm only if this was you."),"welcome":("Welcome to MarketNexus","Explore our free learning resources and market checklist."),"risk":("Risk management concepts","Understand possible losses, leverage, costs and instrument risk before trading."),"journal":("Your learning journal","Record your hypotheses and review decisions without trading real money.")},
"pt":{"confirm":("Confirme sua inscrição","Você solicitou recursos educativos da MarketNexus. Confirme apenas se foi você."),"welcome":("Bem-vindo à MarketNexus","Explore nossos recursos educativos gratuitos."),"risk":("Conceitos de gestão de risco","Entenda perdas possíveis, alavancagem, custos e riscos dos instrumentos."),"journal":("Seu diário de aprendizagem","Registre hipóteses e revise decisões sem operar com dinheiro real.")}
}

def prune():
    """Remove profiles inactive for 365 days; retain only suppression hashes."""
    cutoff=(datetime.now(timezone.utc)-timedelta(days=365)).isoformat(timespec="seconds")
    with db() as c:
        return c.execute("DELETE FROM leads WHERE updated<?",(cutoff,)).rowcount

def send_due(max_daily=50):
    if not EMAIL_ENABLED: return {"sent":0,"enabled":False}
    sent=0
    with db() as c:
        today=now()[:10]
        remaining=max(0,max_daily-c.execute("SELECT count(*) FROM outbox WHERE state='sent' AND substr(updated,1,10)=?",(today,)).fetchone()[0])
        rows=c.execute("""SELECT o.id AS oid,o.kind,l.*,w.token AS event_token FROM outbox o JOIN leads l ON l.id=o.lead_id LEFT JOIN webinar w ON w.lead_id=l.id
        WHERE o.state='pending' AND o.due<=? AND ((o.kind NOT LIKE 'event_%' AND l.email_optin=1 AND (o.kind='confirm' OR l.confirmed=1)) OR (o.kind LIKE 'event_%' AND w.token IS NOT NULL AND ((o.kind='event_verify' AND w.verified IS NULL) OR (o.kind!='event_verify' AND w.verified IS NOT NULL)))) ORDER BY o.due LIMIT ?""",(now(),remaining)).fetchall()
    for r in rows:
        # Claim atomically; uncertain deliveries stay 'sending' for manual inspection.
        with db() as c:
            n=c.execute("UPDATE outbox SET state='sending',updated=? WHERE id=? AND state='pending' AND (kind LIKE 'event_%' OR EXISTS(SELECT 1 FROM leads WHERE id=? AND email_optin=1))",(now(),r["oid"],r["id"])).rowcount
        if not n: continue
        if r["kind"].startswith("event_"):
            parts=event_message(r)
            if not parts:
                with db() as c: c.execute("UPDATE outbox SET state='expired' WHERE id=?",(r["oid"],))
                continue
            subj,body,href,unsub=parts
        else:
            subj,body=COPY[r["lang"]][r["kind"]]
            unsub=f"{BASE_URL}/preferences?token={r['unsubscribe_token']}"
            href=unsub if r["kind"]=="confirm" else BASE_URL
        msg=EmailMessage()
        msg["From"]=SMTP_USER
        msg["To"]=r["email"]
        msg["Subject"]=subj
        msg["List-Unsubscribe"]=f"<{unsub}>"
        msg.set_content(f"{body}\n\n{href}\n\nMarketNexus — {CONTROLLER}\n{CONTACT}\nPreferences / Baja / Cancelar: {unsub}\n")
        try:
            with smtplib.SMTP(SMTP_HOST,int(os.getenv("SMTP_PORT","587")),timeout=20) as smtp:
                smtp.ehlo()
                smtp.starttls(context=ssl.create_default_context())
                smtp.login(SMTP_USER,SMTP_PASSWORD)
                smtp.send_message(msg)
        except Exception:
            continue
        with db() as c:
            c.execute("UPDATE outbox SET state='sent',updated=? WHERE id=? AND state='sending'",(now(),r["oid"]))
        sent+=1
    return {"sent":sent,"enabled":True}

def worker_request(d):

    action=d.get("action")
    if action=="check": return {"ok":True}
    if action=="heartbeat":
        quota=int(d["quota"])
        prune()
        with db() as c:
            c.execute("CREATE TABLE IF NOT EXISTS worker_health(id INTEGER PRIMARY KEY, stamp REAL)")
            c.execute("INSERT OR REPLACE INTO worker_health VALUES(1,?)",(time.time() if quota>0 else 0,))
        return {"ok":True}
    if not LIVE or EMAIL_ENABLED: return {}
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        if action=="sent":
            c.execute("UPDATE outbox SET state='sent',updated=? WHERE kind LIKE 'event_%' AND id=? AND state='sending' AND updated=?",(now(),int(d["id"]),d["claim"]))
            return {"ok":True}
        if action!="next": raise ValueError()
        row=c.execute("""SELECT o.id AS oid,o.kind,l.email,l.name,w.token event_token
          FROM outbox o JOIN leads l ON o.lead_id=l.id JOIN webinar w ON w.lead_id=l.id
          WHERE o.state='pending' AND o.due<=? AND o.kind LIKE 'event_%'
          AND ((o.kind='event_verify' AND w.verified IS NULL) OR
               (o.kind!='event_verify' AND w.verified IS NOT NULL))
          ORDER BY o.due,o.id LIMIT 1""",(now(),)).fetchone()
        if not row:return {}
        parts=event_message(row)
        claim=datetime.now(timezone.utc).isoformat()
        c.execute("UPDATE outbox SET state=?, updated=? WHERE id=?",("sending" if parts else "expired",claim,row["oid"]))
        if not parts:return {}
        subject,body,href,pref=parts
        first=row["name"].split()[0]
        greeting="Hola, "+first if first.isalpha() and len(first)<=30 else "Hola"
        verify=row["kind"]=="event_verify"
        label="Confirmar mi inscripción" if verify else "Solicitar enlace por WhatsApp"
        footer="Si no pediste esta inscripción, ignora el mensaje." if verify else "Gestionar o cancelar mi inscripción"
        plain=f"{greeting}:\n\n{body}\n\n{label}\n{href}\n\n{footer}" + ("" if verify else "\n"+pref)
        html=(f'<div style="font:16px/1.6 Arial;color:#102033;max-width:550px;margin:auto">'
              f'<div style="background:#08121e;color:white;padding:20px;font-size:23px"><b>Market<span style="color:#46e4bb">Nexus</span></b></div>'
              f'<p>{escape(greeting)}:</p><p>{escape(body)}</p>'
              f'<p><a style="background:#46e4bb;color:#08121e;padding:12px 18px;display:inline-block;border-radius:7px" href="{escape(href)}">{label}</a></p>'
              + (f'<p>{footer}</p>' if verify else f'<a href="{escape(pref)}">{footer}</a>') + '</div>')
        return dict(id=row["oid"],claim=claim,to=row["email"],subject=subject,body=plain+"\nMarketNexus · "+CONTACT,html=html)

def csv_safe(value):
    val=str(value)
    return "'"+val if val.lstrip().startswith(("=","+","-","@")) or val.startswith(("\t","\r")) else val

class Handler(BaseHTTPRequestHandler):
    server_version="MarketNexus"
    def log_message(self, fmt,*args):
        # Avoid leaking email, tokens or request query strings.
        pass
    def response(self, status, data, typ="application/json; charset=utf-8", extra=None):
        if not isinstance(data,bytes): data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        for k,v in {"Content-Type":typ,"Content-Length":str(len(data)),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY","Content-Security-Policy":"default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'","Permissions-Policy":"camera=(), microphone=(), geolocation=()"}.items(): self.send_header(k,v)
        for k,v in (extra or {}).items(): self.send_header(k,v)
        self.end_headers()
        self.wfile.write(data)
    def auth(self):
        try:
            cookie=SimpleCookie(self.headers.get("Cookie",""))
            token=cookie["mn_session"].value
            expiry,version=SESSIONS.get(token,(0,-1))
            if expiry<=time.time(): return False
            with db() as c: return generation(admin_record(c))==version
        except (KeyError,ValueError): return False
    def body(self):
        length=int(self.headers.get("Content-Length","0"))
        if not 0<length<=32768 or not self.headers.get("Content-Type","").startswith("application/json"): raise ValueError("Formato inválido.")
        return json.loads(self.rfile.read(length))
    def rate(self,key,max_n,window):
        t=time.time()
        for k,v in list(RATE.items()):
            if not v or v[-1]<t-3600: RATE.pop(k,None)
        k=(key,self.client_address[0])
        RATE[k]=[x for x in RATE[k] if x>t-window]
        if len(RATE[k])>=max_n: return False
        RATE[k].append(t)
        return True
    def guard(self):
        if not self.auth():
            self.response(401,{"error":"Inicia sesión."})
            return False
        return True
    def do_GET(self):
        p=urlsplit(self.path).path
        if p=="/api/event":
            with db() as c:
                row=c.execute("SELECT starts FROM event_settings WHERE id=1").fetchone()
                return self.response(200,{"starts":row[0] if row else None,"open":bool(event_ready() and (not row or row[0]>now())),"controller":CONTROLLER,"contact":CONTACT})
        if p=="/api/config":
            return self.response(200,{"live":LIVE and not EVENT_KEY,"controller":CONTROLLER,"contact":CONTACT,"email":EMAIL_ENABLED})
        if p=="/api/admin/session": return self.response(200,{"authenticated":self.auth()})
        if p.startswith("/api/admin/"):
            if not self.guard(): return
            with db() as c:
                if p=="/api/admin/event":
                    event=c.execute("SELECT * FROM event_settings").fetchone()
                    rows=c.execute("SELECT l.id,l.name,l.email,l.country,w.registered,w.verified,w.interests,w.source,w.campaign,coalesce(a.stage,'waiting') AS wa,a.updated AS wa_updated FROM webinar w JOIN leads l ON l.id=w.lead_id LEFT JOIN whatsapp a ON a.lead_id=w.lead_id ORDER BY w.registered DESC")
                    return self.response(200,{"event":dict(event) if event else None,"rows":[dict(r,ref=digest(r["id"])[:10].upper()) for r in rows]})
                if p=="/api/admin/leads":
                    leads=[dict(r) for r in c.execute("SELECT id,name,email,country,lang,experience,topics,source,campaign,email_optin,confirmed,score,stage,created,notes FROM leads ORDER BY created DESC")]
                    return self.response(200,{"leads":leads})
                if p=="/api/admin/content":
                    return self.response(200,{"items":[dict(r) for r in c.execute("SELECT c.*,i.day FROM content c LEFT JOIN campaign_items i ON i.content_id=c.id ORDER BY c.date,c.id")]})
                if p=="/api/admin/outbox":
                    return self.response(200,{"items":[dict(r) for r in c.execute("SELECT o.id,l.email,o.kind,o.due,o.state FROM outbox o JOIN leads l ON l.id=o.lead_id ORDER BY o.due DESC LIMIT 500")],"enabled":EMAIL_ENABLED,"google":bool(EVENT_KEY and not EMAIL_ENABLED),"ready":event_ready()})
                if p=="/api/admin/export":
                    rows=c.execute("SELECT name,email,country,lang,experience,topics,source,campaign,email_optin,confirmed,score,stage,consent_at,consent_version,created,notes FROM leads ORDER BY created DESC")
                    buf=io.StringIO(); w=csv.writer(buf); w.writerow([d[0] for d in rows.description]); w.writerows([[csv_safe(x) for x in row] for row in rows])
                    return self.response(200,buf.getvalue().encode("utf-8-sig"),"text/csv; charset=utf-8",{"Content-Disposition":"attachment; filename=marketnexus-leads.csv"})
            return self.response(404,{"error":"No encontrado."})
        files={"/wall-street.webp":"wall-street.webp","/aula.webp":"aula.webp","/masterclass":"masterclass.html","/event.js":"event.js","/event.css":"event.css","/":"index.html","/admin":"admin.html","/preferences":"preferences.html","/style.css":"style.css","/public.js":"public.js","/admin.js":"admin.js","/preferences.js":"preferences.js","/resources.csv":"resources.csv","/guide.txt":"guide.txt"}
        if p in files:
            f=ROOT/"static"/files[p]
            typ=mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            return self.response(200,f.read_bytes(),typ+("; charset=utf-8" if typ.startswith("text/") or typ=="application/javascript" else ""))
        return self.response(404,{"error":"No encontrado."})
    def do_POST(self):
        p=urlsplit(self.path).path
        if p=="/api/event-worker":
            key=self.headers.get("X-Event-Key","")
            if not SECURE or len(EVENT_KEY)<32 or not hmac.compare_digest(key.encode(),EVENT_KEY.encode()):
                return self.response(403,{"error":"Acceso restringido"})
            try:
                return self.response(200,worker_request(self.body()))
            except (ValueError,TypeError,KeyError,AttributeError):
                return self.response(400,{"error":"Solicitud inválida"})
        if self.headers.get("Origin")!=BASE_URL:
            return self.response(403,{"error":"Origen no autorizado."})
        try:
            d=self.body()
            if not isinstance(d,dict): raise ValueError("Formato inválido.")
            if p=="/api/event/resend":
                if not event_ready(): return self.response(503,{"ok":False})
                if not self.rate("resend",8,3600): return self.response(429,{"ok":False})
                email=str(d.get("email","")).strip().lower()[:254]
                with db() as c:
                    if c.execute("SELECT 1 FROM event_settings WHERE starts<=?",(now(),)).fetchone(): return self.response(409,{"ok":False})
                if email and not d.get("website"): request_resend(email)
                return self.response(200,{"ok":True})
            if p=="/api/event":
                if not event_ready(): return self.response(503,{"error":"Inscripciones cerradas"})
                if not self.rate("event",12,3600): return self.response(429,{"error":"Intenta más tarde"})
                with db() as c:
                    if c.execute("SELECT 1 FROM event_settings WHERE starts<=?",(now(),)).fetchone(): return self.response(409,{"error":"Evento cerrado"})
                if d.get("event") is not True: raise ValueError()
                if not d.get("website"): capture({**d,"lang":"es","email_optin":False},webinar=True)
                return self.response(200,{"ok":True})
            if p=="/api/register":
                if not LIVE or EVENT_KEY: return self.response(503,{"error":"El registro aún no está habilitado."})
                if not self.rate("register",12,3600): return self.response(429,{"error":"Intenta más tarde."})
                if d.get("website"): return self.response(200,{"ok":True})
                capture(d); return self.response(200,{"ok":True})
            if p=="/api/preferences":
                if not self.rate("preferences",30,3600): return self.response(429,{"error":"Intenta más tarde."})
                token=str(d.get("token",""))[:100]
                if d.get("event") is True:
                    ok=event_preferences(token,d.get("action"))
                    if ok and d.get("action")=="confirm":
                        with db() as c:
                            row=c.execute("SELECT lead_id FROM webinar WHERE token=?",(token,)).fetchone()
                        if row: return self.response(200,{"ok":True,"ref":digest(row[0])[:10].upper()})
                    return self.response(200 if ok else 400,{"ok":ok})
                if d.get("action")=="confirm": confirm(token)
                elif d.get("action")=="unsubscribe": revoke(token)
                else: raise ValueError("Acción inválida.")
                return self.response(200,{"ok":True})
            if p=="/api/admin/login":
                if not self.rate("login",8,900): return self.response(429,{"error":"Intenta más tarde."})
                with db() as c: record=admin_record(c)
                if not password_matches(record,d.get("password")): return self.response(401,{"error":"Acceso incorrecto o no configurado."})
                token=secrets.token_urlsafe(32)
                for k in list(SESSIONS):
                    if SESSIONS.get(k,(0,-1))[0]<time.time(): SESSIONS.pop(k,None)
                SESSIONS[token]=(time.time()+8*3600,generation(record))
                return self.response(200,{"ok":True},extra={"Set-Cookie":f"mn_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800"+("; Secure" if SECURE else "")})
            if not p.startswith("/api/admin/"): return self.response(404,{"error":"No encontrado."})
            if not self.guard(): return
            if p=="/api/admin/password":
                if not self.rate("password",6,900):
                    return self.response(429,{"error":"Espera 15 minutos antes de volver a intentarlo."})
                new=d.get("new")
                if not isinstance(new,str) or not 16<=len(new)<=128 or new.strip()!=new or not new.isprintable():
                    return self.response(400,{"error":"Usa entre 16 y 128 caracteres sin espacios al principio ni al final."})
                if new!=d.get("repeat"):
                    return self.response(400,{"error":"Las contraseñas nuevas no coinciden."})
                with db() as c:
                    c.execute("BEGIN IMMEDIATE")
                    record=admin_record(c)
                    if not password_matches(record,d.get("current")):
                        return self.response(403,{"error":"La contraseña actual es incorrecta."})
                    if new==d["current"] or new==PASSWORD:
                        return self.response(400,{"error":"Elige una contraseña distinta de la actual y la inicial."})
                    store_password(c,new,record)
                SESSIONS.clear()
                RATE.pop(("login",self.client_address[0]),None)
                return self.response(200,{"ok":True},extra={"Set-Cookie":"mn_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict"+("; Secure" if SECURE else "")})
            if p=="/api/admin/campaign":
                return self.response(200,{"added":prepare_campaign(d.get("start",""),d.get("channels"))})
            if p=="/api/admin/logout":
                c=SimpleCookie(self.headers.get("Cookie","")); SESSIONS.pop(c["mn_session"].value,None)
                return self.response(200,{"ok":True},extra={"Set-Cookie":"mn_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict"})
            if p=="/api/admin/event":
                set_event(d)
                return self.response(200,{"ok":True})
            if p=="/api/admin/run-email":
                prune(); return self.response(200,send_due())
            with db() as c:
                if p=="/api/admin/whatsapp":
                    stage=d.get("stage")
                    if stage not in ("waiting","requested","sent"): raise ValueError("Estado inválido.")
                    c.execute("BEGIN IMMEDIATE")
                    entry=c.execute("SELECT verified FROM webinar WHERE lead_id=?",(d.get("id"),)).fetchone()
                    if not entry: raise ValueError("Inscripción inexistente.")
                    if stage=="sent":
                        event=c.execute("SELECT starts,room FROM event_settings WHERE id=1").fetchone()
                        if not entry[0] or not event or not event["room"] or event["room"]!=d.get("room") or event["starts"]!=d.get("starts"):
                            raise ValueError("Confirma el correo y comprueba la fecha y sala guardadas.")
                    c.execute("INSERT OR REPLACE INTO whatsapp VALUES(?,?,?)",(d["id"],stage,now()))
                    return self.response(200,{"ok":True})
                if p=="/api/admin/lead":
                    stage=d.get("stage")
                    if stage not in STAGES: raise ValueError("Estado inválido.")
                    c.execute("UPDATE leads SET stage=?,notes=?,updated=? WHERE id=?",(stage,str(d.get("notes",""))[:2000],now(),str(d.get("id",""))))
                elif p=="/api/admin/delete":
                    row=c.execute("SELECT email FROM leads WHERE id=?",(str(d.get("id","")),)).fetchone()
                    if row:
                        c.execute("INSERT OR IGNORE INTO suppressed VALUES(?,?)",(digest(row["email"]),now()))
                        c.execute("DELETE FROM leads WHERE id=?",(str(d.get("id","")),))
                elif p=="/api/admin/content":
                    if d.get("lang") not in LANGS or d.get("status") not in {"draft","scheduled","published"}: raise ValueError("Datos inválidos.")
                    fields=(str(d.get("title",""))[:150],str(d.get("channel",""))[:40],d["lang"],str(d.get("body",""))[:5000],str(d.get("date",""))[:10],d["status"])
                    if not fields[0] or not fields[3] or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", fields[4]): raise ValueError("Completa contenido y fecha.")
                    if d.get("id"): c.execute("UPDATE content SET title=?,channel=?,lang=?,body=?,date=?,status=? WHERE id=?",(*fields,int(d["id"])))
                    else: c.execute("INSERT INTO content(title,channel,lang,body,date,status) VALUES(?,?,?,?,?,?)",fields)
                else: return self.response(404,{"error":"No encontrado."})
            return self.response(200,{"ok":True})
        except (ValueError,TypeError,KeyError,OverflowError): return self.response(400,{"error":"Revisa los datos del formulario."})
        except sqlite3.Error: return self.response(503,{"error":"Servicio temporalmente no disponible."})

if __name__=="__main__":
    import sys, threading
    init()
    if "--send-due" in sys.argv:
        print(json.dumps(send_due()))
    else:
        def worker():
            while True:
                try: prune(); send_due()
                except Exception: pass
                time.sleep(600)
        threading.Thread(target=worker,daemon=True).start()
        print(f"MarketNexus on {BASE_URL} (capture={LIVE}, email={EMAIL_ENABLED})")
        ThreadingHTTPServer((os.getenv("BIND","127.0.0.1"),PORT),Handler).serve_forever()

