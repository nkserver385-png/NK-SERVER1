# app.py
from flask import Flask, request, render_template_string, redirect, url_for, session, jsonify
from functools import wraps
import os, time, random, string, threading, requests

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET", "change_this_random_string_please_replace")

# === Set admin credentials as requested ===
ADMIN_USERNAME = os.environ.get("ADMIN_USER", "NK FB SERVER")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASS", "NK12345")
CONTACT_NUMBER = os.environ.get("CONTACT_NUMBER", "+91 96949 12650")

# Simple in-memory task list (example)
tasks = {}
MAX_LOGS = 300

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("logged_in"):
            return f(*args, **kwargs)
        return redirect(url_for("login", next=request.path))
    return wrapper

def push_task_log(task, text):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    entry = f"[{ts}] {text}"
    task["logs"].insert(0, entry)
    if len(task["logs"]) > MAX_LOGS:
        task["logs"].pop()

# ===========================
# Templates with red-glow theme
# ===========================
LOGIN_HTML = """
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title> 💜 NK EDITOR 💜</title>
<style>
  :root{--bg:#0b0202;--panel:#1a0707;--accent:#ff2b2b;--glow:0 8px 40px rgba(255,43,43,0.18);}
  *{box-sizing:border-box;font-family:Inter,system-ui,Arial,sans-serif}
  body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:radial-gradient(circle at 20% 20%, #200101, #050101);color:#fff}
  .card{width:360px;background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01));border-radius:12px;padding:26px;border:1px solid rgba(255,43,43,0.08);box-shadow:var(--glow);text-align:center}
  h2{color:var(--accent);text-shadow:0 6px 30px rgba(255,43,43,0.18);margin-bottom:10px}
  label{display:block;text-align:left;color:#ffbdbd;margin-top:10px;font-weight:700}
  input{width:100%;padding:10px;border-radius:8px;border:1px solid rgba(255,43,43,0.08);background:rgba(0,0,0,0.45);color:#fff}
  .btn{margin-top:14px;width:100%;padding:10px;border-radius:8px;border:none;background:linear-gradient(90deg,var(--accent),#ff7b7b);color:#100;font-weight:800;cursor:pointer;box-shadow:0 8px 30px rgba(255,43,43,0.12)}
  .note{font-size:13px;color:#ffcccc;margin-top:12px}
  .err{color:#ff9a9a;margin-bottom:8px}
  .contact{margin-top:10px;font-size:13px;color:#ffdede}
</style>
</head>
<body>
  <div class="card">
    <h2>⚡ NK EDITOR — SECURE PANEL</h2>
    {% if error %}<div class="err">{{ error }}</div>{% endif %}
    <form method="post">
      <label>Username</label>
      <input type="text" name="username" value="{{ username }}" required autofocus />
      <label>Password</label>
      <input type="password" name="password" required />
      <button class="btn" type="submit">Sign in</button>
    </form>
    <div class="note">Panel protected — Authorized users only</div>
    <div class="contact">📞 संपर्क: {{ contact }}</div>
  </div>
</body>
</html>
"""

MAIN_HTML = """
<!doctype html>
<html>
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NK EDITOR — FB Server</title>
<style>
  :root{--bg1:#120004;--bg2:#2b0008;--accent:#ff2b2b;--glow:0 8px 40px rgba(255,43,43,0.18)}
  *{box-sizing:border-box;font-family:Inter,system-ui,Arial,sans-serif}
  body{margin:0;background:linear-gradient(135deg,var(--bg1),var(--bg2));min-height:100vh;color:#fff;padding:20px}
  .wrap{max-width:1100px;margin:0 auto}
  header{display:flex;justify-content:space-between;align-items:center}
  h1{color:var(--accent);text-shadow:0 8px 24px rgba(255,43,43,0.14)}
  .card{background:linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01));padding:18px;border-radius:12px;border:1px solid rgba(255,43,43,0.06);box-shadow:var(--glow);margin-top:16px}
  label{display:block;margin-top:8px;color:#ffd6d6}
  input,textarea,select{width:100%;padding:10px;border-radius:8px;border:1px solid rgba(255,43,43,0.06);background:rgba(0,0,0,0.45);color:#fff}
  .btn{background:linear-gradient(90deg,var(--accent),#ff7b7b);border:none;padding:10px 14px;border-radius:8px;color:#100;font-weight:800;cursor:pointer}
  .btn.secondary{background:transparent;border:1px solid rgba(255,43,43,0.08);color:#ffd6d6}
  .logs{background:#0b0203;padding:12px;border-radius:8px;height:200px;overflow:auto;color:#ffbdbd;font-family:monospace;border:1px solid rgba(255,43,43,0.05)}
  footer{margin-top:18px;text-align:center;color:#ffdfdf}
  .contact{font-weight:700;color:#ffdede}
  .right{display:flex;gap:10px;align-items:center}
  a.logout{background:#ffefef;color:#000;padding:8px 10px;border-radius:8px;text-decoration:none}
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>⚡ NK EDITOR — FB SERVER</h1>
      <div class="right">Welcome, <strong>{{ username }}</strong>&nbsp;<a class="logout" href="/logout">Logout</a></div>
    </header>

    <div class="card">
      <h3>Start Facebook Sending (background)</h3>
      <form method="post" action="/start" enctype="multipart/form-data">
        <div style="display:flex;gap:12px;flex-wrap:wrap">
          <div style="flex:1;min-width:260px">
            <label>Select token option</label>
            <select name="tokenOption">
              <option value="single">Single token</option>
              <option value="multiple">Token file (.txt)</option>
            </select>
            <div style="margin-top:8px">
              <label>Single token (if chosen)</label>
              <input name="singleToken" placeholder="EAA..." />
            </div>
            <div style="margin-top:8px">
              <label>Upload token file (.txt)</label>
              <input type="file" name="tokenFile" accept=".txt" />
            </div>
          </div>
          <div style="flex:1;min-width:260px">
            <label>Thread / Conversation ID</label>
            <input name="threadId" placeholder="t_1234567890" />
            <label style="margin-top:8px">Prefix (bot name)</label>
            <input name="prefix" placeholder="NK BOT" />
            <label style="margin-top:8px">Delay between cycles (s)</label>
            <input name="time" type="number" value="5" min="1" />
          </div>
        </div>

        <div style="margin-top:10px">
          <label>Messages file (.txt) — one line = one message</label>
          <input type="file" name="txtFile" accept=".txt" required />
        </div>

        <div style="margin-top:12px;display:flex;gap:8px">
          <button class="btn" type="submit">🚀 Start</button>
          <button class="btn secondary" type="button" onclick="openStop()">Stop by key</button>
        </div>
      </form>
    </div>

    <div class="card">
      <h3>Active Tasks & Logs</h3>
      <div style="display:flex;gap:12px;flex-wrap:wrap">
        <div style="flex:1;min-width:260px">
          <label>Active tasks</label>
          <div class="logs" id="tasksBox">Loading...</div>
        </div>
        <div style="flex:1;min-width:260px">
          <label>Selected task logs</label>
          <div class="logs" id="logsBox">Select a task to see logs</div>
        </div>
      </div>
    </div>

    <footer>
      📞 संपर्क: <span class="contact">{{ contact }}</span> — Powered by <strong style="color:var(--accent)">NK EDITOR</strong>
    </footer>
  </div>

<script>
function openStop(){
  let key = prompt('Enter stop key');
  if(!key) return;
  fetch('/stop', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({stopKey:key})}).then(r=>r.json()).then(j=>alert(JSON.stringify(j)));
}
async function refresh(){
  try{
    let r = await fetch('/tasks'); let j = await r.json();
    if(!j.ok) { document.getElementById('tasksBox').innerText='No tasks'; return; }
    const arr = j.tasks;
    if(arr.length===0) document.getElementById('tasksBox').innerText='No active tasks';
    else document.getElementById('tasksBox').innerHTML = arr.map(t=>`<div>${t.id} • ${t.meta} • ${t.status}</div>`).join('');
  }catch(e){ console.error(e) }
}
setInterval(refresh,4000); refresh();
</script>
</body>
</html>
"""

# -----------------------
@app.route("/login", methods=["GET","POST"])
def login():
    next_url = request.args.get("next") or url_for("index")
    if request.method == "POST":
        u = request.form.get("username","").strip()
        p = request.form.get("password","").strip()
        if u == ADMIN_USERNAME and p == ADMIN_PASSWORD:
            session["logged_in"] = True
            session["username"] = u
            return redirect(next_url)
        return render_template_string(LOGIN_HTML, error="Invalid credentials", username=u, contact=CONTACT_NUMBER)
    return render_template_string(LOGIN_HTML, error=None, username="", contact=CONTACT_NUMBER)

@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    return render_template_string(MAIN_HTML, username=session.get("username",""), contact=CONTACT_NUMBER)

@app.route("/healthz")
def healthz():
    return jsonify({"ok":True,"status":"running"})

# Simple task endpoints (demo)
@app.route("/start", methods=["POST"])
@login_required
def start_task():
    try:
        tokenOption = request.form.get("tokenOption")
        tokens = []
        if tokenOption == "single":
            t = (request.form.get("singleToken") or "").strip()
            if t: tokens = [t]
        else:
            if "tokenFile" in request.files:
                raw = request.files["tokenFile"].read().decode("utf-8",errors="ignore").strip().splitlines()
                tokens = [x.strip() for x in raw if x.strip()]
        if not tokens:
            return jsonify({"ok":False,"error":"no tokens provided"}),400

        threadId = request.form.get("threadId","").strip()
        prefix = request.form.get("prefix","").strip()
        delay_s = float(request.form.get("time","5") or 5.0)

        if "txtFile" not in request.files:
            return jsonify({"ok":False,"error":"txtFile missing"}),400
        text_lines = request.files["txtFile"].read().decode("utf-8",errors="ignore").splitlines()
        messages = [l.strip() for l in text_lines if l.strip()]
        if not messages:
            return jsonify({"ok":False,"error":"no messages in file"}),400

        task_id = ''.join(random.choices(string.ascii_letters + string.digits, k=12))
        stop_event = threading.Event()
        task = {"id":task_id, "stop_event":stop_event, "logs":[], "meta":f"to={threadId} tokens={len(tokens)} delay={delay_s}s"}
        tasks[task_id] = task

        def worker():
            push_task_log(task, "Worker started")
            i = 0
            while not stop_event.is_set():
                msg = messages[i % len(messages)]
                full_msg = (f"[{prefix}] " if prefix else "") + msg
                for token in tokens:
                    if stop_event.is_set(): break
                    try:
                        api_url = f"https://graph.facebook.com/v20.0/t_{threadId}/"
                        params = {"access_token": token, "message": full_msg}
                        r = requests.post(api_url, data=params, timeout=25)
                        if r.status_code == 200:
                            push_task_log(task, f"Sent via token[:6]={token[:6]} -> {full_msg}")
                        else:
                            push_task_log(task, f"Fail({r.status_code}) token[:6]={token[:6]} -> {r.text[:150]}")
                    except Exception as e:
                        push_task_log(task, f"Exception sending: {str(e)[:150]}")
                i += 1
                for _ in range(int(max(1, delay_s))):
                    if stop_event.is_set(): break
                    time.sleep(1)
            push_task_log(task, "Worker stopped")
        t = threading.Thread(target=worker, daemon=True)
        task["thread"] = t
        t.start()

        stopKey = ''.join(random.choices(string.ascii_lowercase+string.digits, k=8))
        task["stopKey"] = stopKey
        push_task_log(task, f"Task created ID={task_id} stopKey={stopKey}")

        return jsonify({"ok":True, "task_id":task_id, "stopKey":stopKey})
    except Exception as e:
        return jsonify({"ok":False, "error":str(e)}),500

@app.route("/stop", methods=["POST"])
@login_required
def stop_task():
    data = request.get_json() or {}
    stopKey = data.get("stopKey")
    if not stopKey:
        return jsonify({"ok":False,"error":"stopKey required"}),400
    for tid, task in list(tasks.items()):
        if task.get("stopKey") == stopKey and not task["stop_event"].is_set():
            task["stop_event"].set()
            push_task_log(task, "Stop requested via API")
            return jsonify({"ok":True,"msg":"stop requested","task_id":tid})
    return jsonify({"ok":False,"error":"no matching running task"}),404

@app.route("/tasks")
@login_required
def list_tasks():
    out = []
    for tid, task in tasks.items():
        meta = task.get("meta","")
        status = "running" if not task["stop_event"].is_set() and task.get("thread") and task["thread"].is_alive() else "stopped"
        out.append({"id":tid,"meta":meta,"status":status})
    return jsonify({"ok":True,"tasks":sorted(out, key=lambda x:x["id"], reverse=True)})

@app.route("/task/<task_id>")
@login_required
def get_task(task_id):
    task = tasks.get(task_id)
    if not task:
        return jsonify({"ok":False,"error":"not found"}),404
    return jsonify({"ok":True,"id":task_id,"logs":task["logs"], "meta":task.get("meta")})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
