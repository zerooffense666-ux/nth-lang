"""
NTH Language - Universal UI Generator
Generates ultra-fast, zero-dependency, reactive Glassmorphism UI Dashboards
for ANY calculation app, company dashboard, or tool written in NTH.
Zero npm. Zero React. Pure instant reactive web app.
"""

from ast import *

def expr_to_js(node):
    """Convert NTH AST expression into client-side reactive JavaScript."""
    if isinstance(node, NumberLit):
        return str(node.value)
    if isinstance(node, StringLit):
        return f'"{node.value}"'
    if isinstance(node, BoolLit):
        return "true" if node.value else "false"
    if isinstance(node, NameRef):
        return f"getState('{node.name}')"
    if isinstance(node, BinaryOp):
        left = expr_to_js(node.left)
        right = expr_to_js(node.right)
        op = node.op
        if op == "and": op = "&&"
        elif op == "or": op = "||"
        return f"({left} {op} {right})"
    if isinstance(node, UnaryOp):
        operand = expr_to_js(node.operand)
        op = "!" if node.op == "not" else node.op
        return f"({op}{operand})"
    if isinstance(node, FuncCall):
        args = ", ".join(expr_to_js(a) for a in node.args)
        return f"{node.name}({args})"
    if isinstance(node, MethodCall):
        args = ", ".join(expr_to_js(a) for a in node.args)
        if node.obj == "file" and node.method == "write":
            return f"exportFile({args})"
        return f"{node.obj}_{node.method}({args})"
    if isinstance(node, StoreStmt):
        key = expr_to_js(node.key)
        val = expr_to_js(node.value)
        return f"nthStore({key}, {val})"
    if isinstance(node, RetrieveExpr):
        key = expr_to_js(node.key)
        default = expr_to_js(node.default)
        return f"nthRetrieve({key}, {default})"
    return "0"

def generate_ui_html(app_def):
    """Generate self-contained, reactive Glassmorphism dashboard HTML."""
    app_name = app_def.name
    display_title = app_name.replace("_", " ").title()

    inputs = [s for s in app_def.body if isinstance(s, InputDef)]
    metrics = [s for s in app_def.body if isinstance(s, VarAssign)]
    buttons = [s for s in app_def.body if isinstance(s, ButtonDef)]

    # Generate input controls
    inputs_html = ""
    for inp in inputs:
        name = inp.name
        label = name.replace("_", " ").capitalize()
        default_val = "100" if name in ("sales", "a", "x") else ("20" if name in ("expenses", "b", "y") else "10")
        inputs_html += f"""
        <div class="control-group">
            <div class="control-header">
                <label for="inp_{name}">{label}</label>
                <span class="control-value" id="val_{name}">{default_val}</span>
            </div>
            <input type="number" id="inp_{name}" value="{default_val}" step="any" oninput="updateState('{name}', this.value)" class="nth-input">
            <input type="range" id="rng_{name}" value="{default_val}" min="0" max="100000" step="10" oninput="document.getElementById('inp_{name}').value=this.value; updateState('{name}', this.value)" class="nth-slider">
        </div>
        """

    # Generate KPI Metric Cards
    metrics_html = ""
    for m in metrics:
        name = m.name
        label = name.replace("_", " ").upper()
        metrics_html += f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value" id="metric_{name}">0</div>
            <div class="kpi-sub" id="formula_{name}">formula: live</div>
        </div>
        """

    # Generate Action & Operator Buttons
    buttons_html = ""
    for btn in buttons:
        lbl = btn.label
        btn_action_js = expr_to_js(btn.action)
        btn_class = "op-btn" if lbl in ("+", "-", "*", "/", "%", "=") else "action-btn"
        buttons_html += f"""
        <button class="nth-btn {btn_class}" onclick="runAction('{lbl}', () => {{ return {btn_action_js}; }})">
            <span class="btn-text">{lbl}</span>
        </button>
        """

    # Generate Reactive Calculation JS
    calculations_js = ""
    for m in metrics:
        expr_js = expr_to_js(m.value)
        calculations_js += f"""
        try {{
            const val_{m.name} = Number(({expr_js}).toFixed(2));
            state['{m.name}'] = val_{m.name};
            const el_{m.name} = document.getElementById('metric_{m.name}');
            if (el_{m.name}) {{
                animateValue(el_{m.name}, val_{m.name});
            }}
        }} catch(e) {{
            console.error('Error calculating {m.name}:', e);
        }}
        """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NTH Dashboard - {display_title}</title>
    <style>
        :root {{
            --bg-deep: #0a0e17;
            --bg-card: rgba(18, 26, 43, 0.7);
            --border-glow: rgba(56, 189, 248, 0.2);
            --accent-cyan: #38bdf8;
            --accent-purple: #a855f7;
            --accent-emerald: #10b981;
            --accent-amber: #f59e0b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
        }}
        * {{ margin: 0; padding: 0; box-sizing: border-box; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }}
        body {{
            background: radial-gradient(circle at 50% 0%, #1e1b4b 0%, var(--bg-deep) 70%);
            color: var(--text-main);
            min-height: 100vh;
            padding: 30px 20px;
            display: flex;
            flex-direction: column;
            align-items: center;
        }}
        .container {{
            max-width: 1100px;
            width: 100%;
        }}
        header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 30px;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border-glow);
        }}
        .logo-group h1 {{
            font-size: 28px;
            font-weight: 800;
            background: linear-gradient(135deg, var(--accent-cyan), var(--accent-purple));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }}
        .logo-group p {{
            font-size: 13px;
            color: var(--text-muted);
            margin-top: 4px;
        }}
        .badge {{
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(16, 185, 129, 0.15);
            color: var(--accent-emerald);
            padding: 6px 14px;
            border-radius: 9999px;
            font-size: 12px;
            font-weight: 600;
            border: 1px solid rgba(16, 185, 129, 0.3);
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
            gap: 24px;
            margin-bottom: 30px;
        }}
        .glass-panel {{
            background: var(--bg-card);
            backdrop-filter: blur(16px);
            border: 1px solid var(--border-glow);
            border-radius: 18px;
            padding: 24px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.5);
        }}
        .panel-title {{
            font-size: 16px;
            font-weight: 700;
            color: var(--accent-cyan);
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .control-group {{
            margin-bottom: 18px;
        }}
        .control-header {{
            display: flex;
            justify-content: space-between;
            font-size: 14px;
            margin-bottom: 8px;
            font-weight: 600;
        }}
        .control-value {{
            color: var(--accent-cyan);
            font-family: monospace;
            font-size: 15px;
        }}
        .nth-input {{
            width: 100%;
            padding: 12px 14px;
            background: rgba(15, 23, 42, 0.8);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 10px;
            color: #fff;
            font-size: 16px;
            outline: none;
            transition: all 0.2s;
            margin-bottom: 8px;
        }}
        .nth-input:focus {{
            border-color: var(--accent-cyan);
            box-shadow: 0 0 12px rgba(56, 189, 248, 0.3);
        }}
        .nth-slider {{
            width: 100%;
            accent-color: var(--accent-cyan);
            cursor: pointer;
        }}
        .kpis-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 16px;
        }}
        .kpi-card {{
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid rgba(255,255,255,0.06);
            border-radius: 14px;
            padding: 18px;
            text-align: center;
            transition: transform 0.2s, border-color 0.2s;
        }}
        .kpi-card:hover {{
            transform: translateY(-3px);
            border-color: var(--accent-purple);
        }}
        .kpi-label {{
            font-size: 11px;
            color: var(--text-muted);
            letter-spacing: 0.5px;
            font-weight: 700;
            margin-bottom: 8px;
        }}
        .kpi-value {{
            font-size: 26px;
            font-weight: 800;
            color: #fff;
            font-family: monospace;
        }}
        .kpi-sub {{
            font-size: 11px;
            color: var(--accent-emerald);
            margin-top: 6px;
        }}
        .buttons-grid {{
            display: flex;
            flex-wrap: wrap;
            gap: 12px;
            margin-top: 10px;
        }}
        .nth-btn {{
            flex: 1;
            min-width: 90px;
            padding: 14px 20px;
            border: none;
            border-radius: 12px;
            font-size: 15px;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
        }}
        .action-btn {{
            background: linear-gradient(135deg, var(--accent-cyan), #0284c7);
            color: #fff;
            box-shadow: 0 4px 15px rgba(2, 132, 199, 0.3);
        }}
        .action-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(2, 132, 199, 0.5);
        }}
        .op-btn {{
            background: rgba(30, 41, 59, 0.8);
            color: var(--text-main);
            border: 1px solid rgba(255,255,255,0.1);
            font-size: 20px;
        }}
        .op-btn:hover {{
            background: var(--accent-purple);
            transform: translateY(-2px);
        }}
        .log-box {{
            margin-top: 24px;
            background: rgba(5, 8, 15, 0.9);
            border: 1px solid rgba(255,255,255,0.06);
            border-radius: 14px;
            padding: 16px;
            font-family: monospace;
            font-size: 13px;
            max-height: 180px;
            overflow-y: auto;
            color: #a7f3d0;
        }}
        .log-entry {{ margin-bottom: 6px; }}
        .db-table {{
            width: 100%;
            border-collapse: collapse;
            margin-top: 12px;
            font-size: 13px;
        }}
        .db-table th, .db-table td {{
            padding: 10px 14px;
            text-align: left;
            border-bottom: 1px solid rgba(255,255,255,0.06);
        }}
        .db-table th {{
            color: var(--accent-cyan);
            font-weight: 600;
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <div class="logo-group">
                <h1>{display_title}</h1>
                <p>NTH Universal Dashboard • Direct Binary Engine • Zero Dependencies</p>
            </div>
            <div class="badge">
                <span style="width:8px; height:8px; border-radius:50%; background:#10b981; display:inline-block;"></span>
                NTH RUNTIME ACTIVE
            </div>
        </header>

        <div class="grid">
            <!-- INPUT CONTROLS -->
            <div class="glass-panel">
                <div class="panel-title">
                    <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4"></path></svg>
                    Input Parameters
                </div>
                {inputs_html}
            </div>

            <!-- LIVE CALCULATIONS & ACTIONS -->
            <div class="glass-panel">
                <div class="panel-title">
                    <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"></path></svg>
                    Live Computed Metrics
                </div>
                <div class="kpis-grid">
                    {metrics_html}
                </div>

                <div class="panel-title" style="margin-top: 24px;">
                    <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path></svg>
                    Operations & Actions
                </div>
                <div class="buttons-grid">
                    {buttons_html}
                </div>
            </div>
        </div>

        <!-- ZERO-DB BUILT-IN PERSISTENCE -->
        <div class="glass-panel">
            <div class="panel-title">
                <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2 1.5 3 3.5 3h9c2 0 3.5-1 3.5-3V7M4 7c0-2 1.5-3 3.5-3h9c2 0 3.5 1 3.5 3M4 7h16m-8 4v6m-4-3h8"></path></svg>
                Zero-DB Built-in Storage
            </div>
            <table class="db-table">
                <thead>
                    <tr><th>Storage Key</th><th>Saved Value</th><th>Status</th></tr>
                </thead>
                <tbody id="db_rows">
                    <tr><td colspan="3" style="color:var(--text-muted); text-align:center;">No records stored yet. Click an action button above to persist.</td></tr>
                </tbody>
            </table>
            <div class="log-box" id="sys_log">
                <div class="log-entry">> NTH Universal Dashboard initialized successfully.</div>
            </div>
        </div>
    </div>

    <script>
        // Reactive State Engine
        const state = {{}};

        function getState(k) {{
            return Number(state[k]) || 0;
        }}

        function updateState(k, val) {{
            state[k] = Number(val) || 0;
            const el = document.getElementById('val_' + k);
            if (el) el.innerText = val;
            recalculate();
        }}

        function recalculate() {{
            {calculations_js}
        }}

        function log(msg) {{
            const box = document.getElementById('sys_log');
            if (box) {{
                const d = new Date().toLocaleTimeString();
                box.innerHTML += `<div class="log-entry">[$${{d}}] $${{msg}}</div>`;
                box.scrollTop = box.scrollHeight;
            }}
        }}

        // Zero-DB Client Storage
        function nthStore(key, value) {{
            localStorage.setItem('nth_' + key, JSON.stringify(value));
            log(`Zero-DB Stored: key='$${{key}}', value=$${{value}}`);
            refreshDbView();
            return value;
        }}

        function nthRetrieve(key, defaultVal) {{
            const saved = localStorage.getItem('nth_' + key);
            const res = saved ? JSON.parse(saved) : defaultVal;
            log(`Zero-DB Retrieved: key='$${{key}}' => $${{res}}`);
            return res;
        }}

        function refreshDbView() {{
            const tbody = document.getElementById('db_rows');
            let rows = '';
            for (let i = 0; i < localStorage.length; i++) {{
                const k = localStorage.key(i);
                if (k.startsWith('nth_')) {{
                    const realKey = k.replace('nth_', '');
                    const val = localStorage.getItem(k);
                    rows += `<tr><td><strong>$${{realKey}}</strong></td><td>$${{val}}</td><td><span style="color:var(--accent-emerald)">PERSISTED</span></td></tr>`;
                }}
            }}
            if (tbody) {{
                tbody.innerHTML = rows || '<tr><td colspan="3" style="color:var(--text-muted); text-align:center;">No records stored yet.</td></tr>';
            }}
        }}

        function exportFile(filename, content) {{
            const blob = new Blob([String(content)], {{ type: 'text/plain' }});
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            a.click();
            URL.revokeObjectURL(url);
            log(`File Exported: '$${{filename}}' with content '$${{content}}'`);
            return 1;
        }}

        function runAction(label, fn) {{
            try {{
                const res = fn();
                log(`Action executed: [$${{label}}] Result = $${{res}}`);
            }} catch(e) {{
                log(`Action error [$${{label}}]: $${{e.message}}`);
            }}
        }}

        function animateValue(obj, end) {{
            obj.innerText = end.toLocaleString();
        }}

        // Initial setup
        window.onload = () => {{
            // Init inputs into state
            document.querySelectorAll('.nth-input').forEach(inp => {{
                const k = inp.id.replace('inp_', '');
                state[k] = Number(inp.value) || 0;
            }});
            recalculate();
            refreshDbView();
        }};
    </script>
</body>
</html>
"""
    return html
