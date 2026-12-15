import time
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(page_title="Suryajal Guardian | SIET Nilokheri", page_icon="☀️", layout="wide")

TEXT, MUTED, SUN = "#f2f7fc", "#b4cade", "#ffb020"
CARD, LINE = "#10293f", "#2b5273"
OK, WARN, BAD = "#3ddc97", "#ffb020", "#ff5c5c"
V_COL, I_COL = "#7fb2ff", "#ff7a59"

# ---- EDIT THESE IF NEEDED ----
PRESENTED_BY = "Pawan Kumar Sharma (Solo)"

# ------------------------------------------------------------------
# Scenarios, matching the deck: abnormal hydraulic operation of a solar pump.
# All values are synthetic. level: ok / warn
# h = 250 Hz harmonic amplitude, mod = (frequency Hz, depth), noise = random ripple
# ------------------------------------------------------------------
PROFILES = {
    "Normal pumping": dict(
        v=24.0, i=3.21, h=0.10, mod=(0, 0), noise=0.025, level="ok", status="NORMAL",
        pattern="Clean 50 Hz waveform, no side-bands.",
        seen="Operating signature is within the illustrative normal range.",
        action="No action needed. Pump is running normally."),
    "Sunlight drop (not a fault)": dict(
        v=21.0, i=2.70, h=0.10, mod=(0, 0), noise=0.025, level="ok", status="NORMAL",
        pattern="Clean waveform, only the amplitude is lower.",
        seen="Power is lower because of less sunlight, but the signal pattern is still clean.",
        action="No alarm. A lower power alone should not be treated as a pump fault."),
    "Low water level": dict(
        v=24.09, i=1.29, h=0.22, mod=(8, 0.18), noise=0.06, level="warn", status="ANOMALY",
        pattern="Irregular, pulsing current with a higher noise floor.",
        seen="Current draw is much lower and unsteady. This may indicate low water level or dry running.",
        action="Check the water level in the source and the suction side."),
    "Pipe restriction": dict(
        v=23.78, i=2.30, h=0.22, mod=(3, 0.06), noise=0.03, level="warn", status="ANOMALY",
        pattern="Steady current with a stronger 250 Hz harmonic.",
        seen="Delivery may be falling while the pump keeps running. This may indicate a restriction in the pipe.",
        action="Check the delivery valve and the pipe for a restriction."),
}
NAMES = list(PROFILES)
LEVEL_COLOUR = {"ok": OK, "warn": WARN}
F0 = 50

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {{ font-family: Inter, sans-serif; }}
.stApp {{ background: linear-gradient(135deg,#071426 0%,#0b1d33 55%,#102b3d 100%); color:{TEXT}; }}
.block-container {{ padding-top:1.2rem; max-width:1450px; }}
header[data-testid="stHeader"] {{ background: transparent; }}
footer {{ visibility:hidden; }}
[data-testid="stSidebar"] {{ background:#061220; border-right:1px solid {LINE}; }}
[data-testid="stSidebar"] * {{ color:{TEXT}; }}
[data-testid="stSidebar"] div[data-baseweb="select"] * {{ color:#10243a !important; -webkit-text-fill-color:#10243a !important; opacity:1 !important; }}
div[data-baseweb="popover"] li, div[data-baseweb="popover"] li * {{ color:#10243a !important; }}
[data-testid="stSidebar"] div[data-baseweb="select"] input::placeholder {{ color:#10243a !important; -webkit-text-fill-color:#10243a !important; opacity:1 !important; }}
[data-testid="stSidebar"] div[data-baseweb="select"] input:disabled {{ -webkit-text-fill-color:#10243a !important; opacity:1 !important; }}
[data-testid="stSidebar"] [data-testid="stAlert"] * {{ color:#1a3a8a; }}
.hero {{ background:linear-gradient(110deg,rgba(20,66,94,.95),rgba(13,38,62,.95)); border:1px solid {LINE};
        padding:24px 32px; border-radius:18px; margin-bottom:14px; }}
.hero .inst {{ color:#8ed8f5; font-size:1.05rem; font-weight:600; }}
.hero h1 {{ font-size:3rem; line-height:1.1; margin:6px 0; color:#fff; font-weight:800; }}
.hero p {{ color:#d3e2ee; margin:0; font-size:1.25rem; }}
.meta {{ background:rgba(18,43,66,.9); border:1px solid {LINE}; padding:12px 18px; border-radius:13px; height:100%; }}
.meta .k {{ color:{MUTED}; font-size:.95rem; font-weight:600; }}
.meta .v {{ color:#fff; font-size:1.15rem; font-weight:700; margin-top:3px; }}
.meta .n {{ color:{MUTED}; font-size:.8rem; }}
.note {{ background:#332c19; border:1px solid #75602a; color:#f6e5b3; padding:10px 16px; border-radius:10px;
        font-size:.95rem; margin:12px 0 4px; }}
.status {{ border-radius:18px; padding:20px 30px; margin:12px 0 14px; border:2px solid; }}
.status .t {{ font-size:2.6rem; font-weight:800; line-height:1.1; }}
.status .s {{ font-size:1.2rem; margin-top:6px; color:{TEXT}; }}
.status .a {{ font-size:1.2rem; margin-top:8px; font-weight:700; color:#fff; }}
.kpi {{ background:linear-gradient(145deg,#132f4a,#10243a); border:1px solid {LINE}; padding:14px 20px; border-radius:14px; }}
.kpi .k {{ font-size:1.05rem; color:{MUTED}; font-weight:600; }}
.kpi .v {{ font-size:2.3rem; color:#fff; font-weight:800; }}
.kpi .u {{ font-size:1.1rem; color:{MUTED}; margin-left:4px; }}
.kpi .d {{ font-size:.95rem; margin-top:2px; }}
.section {{ color:#fff; font-size:1.5rem; font-weight:750; margin:22px 0 10px; }}
.flow {{ display:flex; align-items:stretch; gap:8px; flex-wrap:wrap; }}
.flow .box {{ flex:1; min-width:170px; background:{CARD}; border:1px solid {LINE}; border-radius:12px; padding:12px 14px; }}
.flow .box b {{ display:block; color:{SUN}; font-size:1.05rem; }}
.flow .box span {{ color:{MUTED}; font-size:.95rem; }}
.flow .arr {{ align-self:center; color:{SUN}; font-size:1.5rem; }}
.card {{ background:{CARD}; border:1px solid {LINE}; border-radius:14px; padding:14px 20px; height:100%; }}
.card h4 {{ margin:0 0 6px; color:{SUN} !important; font-size:1.15rem; }}
.card p, .card li {{ font-size:1.08rem; line-height:1.5; color:{TEXT}; }}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------ signal model
@st.cache_data
def build(name: str):
    p = PROFILES[name]
    idx = NAMES.index(name)
    rng = np.random.default_rng(42 + idx)
    t = np.linspace(0, 0.2, 1000)
    w = 2 * np.pi * F0
    v = np.sqrt(2) * p["v"] * np.sin(w * t) + 0.18 * np.sin(2 * np.pi * 150 * t)
    fm, depth = p["mod"]
    env = 1 + (depth * np.sin(2 * np.pi * fm * t) if fm else 0)
    i = np.sqrt(2) * p["i"] * env * np.sin(w * t - 0.15) + p["h"] * np.sin(2 * np.pi * 250 * t)
    i = i + rng.normal(0, p["noise"], len(t))
    vrms, irms = float(np.sqrt(np.mean(v ** 2))), float(np.sqrt(np.mean(i ** 2)))
    crest = float(np.max(np.abs(i)) / irms)
    freqs = np.fft.rfftfreq(len(t), d=t[1] - t[0])
    spec = np.abs(np.fft.rfft(i)) / len(i) * 2
    k50 = int(np.argmin(np.abs(freqs - F0)))
    others = np.sqrt(np.sum(spec[1:] ** 2) - spec[k50] ** 2)
    sindex = float(others / spec[k50] * 100)
    return dict(t=t, v=v, i=i, vrms=vrms, irms=irms, crest=crest, freqs=freqs, spec=spec, sindex=sindex)


# ------------------------------------------------------------------ sidebar
if "scenario" not in st.session_state:
    st.session_state.scenario = NAMES[0]
if "pending" in st.session_state:
    st.session_state.scenario = st.session_state.pop("pending")

st.sidebar.title("Project Demonstration")
st.sidebar.caption("Suryajal Guardian · SIET Nilokheri")
auto = st.sidebar.toggle("Auto demo (changes every 6 seconds)", key="auto")
scenario = st.sidebar.selectbox("Select operating condition", NAMES, key="scenario", disabled=auto)
st.sidebar.markdown(f"**Now showing:** {scenario}")
st.sidebar.markdown("---")
st.sidebar.info("Concept stage. The 24V lab rig is still to be built, and hardware validation "
                "with real pump data is future work.")

P = PROFILES[scenario]
D = build(scenario)
colour = LEVEL_COLOUR[P["level"]]
power = D["vrms"] * D["irms"]
normal_i = build(NAMES[0])["irms"]

# --------------------------------------------------------------------- hero
st.markdown("""
<div class="hero">
<div class="inst">Haryana IDEATHON 2026 · SIET Nilokheri · Electronics & Communication Engineering</div>
<h1>☀️ Suryajal Guardian</h1>
<p>Edge-AI layer that detects abnormal solar irrigation pump operation using electrical signature intelligence</p>
</div>
""", unsafe_allow_html=True)

cols = st.columns(3) + st.columns(3)
items = [("Presented by", PRESENTED_BY, ""), ("District & institution", "Karnal, Haryana · SIET Nilokheri", ""),
         ("Project mentor", "Dr. Shiv Kumar Goel, ECE Dept.", ""),
         ("Competition", "Haryana IDEATHON 2026", ""),
         ("Achievement", "4th Rank*", "*As informed by organisers"),
         ("Current stage", "Concept ready · 24V lab rig to be built", "")]
for col, (k, v_, n) in zip(cols, items):
    col.markdown(f'<div class="meta"><div class="k">{k}</div><div class="v">{v_}</div>'
                 f'<div class="n">{n}</div></div>', unsafe_allow_html=True)

st.markdown('<div class="note"><b>Demonstration mode:</b> All displayed readings, waveforms, frequency spectra '
            'and condition indications are synthetic illustrative data. They are not live sensor measurements, '
            'field-test results, or validated AI/ML predictions. No precision or recall has been measured yet.</div>',
            unsafe_allow_html=True)

# ------------------------------------------------------------------ problem
st.markdown('<div class="section">The hidden hydraulic gap</div>', unsafe_allow_html=True)
a, b, c = st.columns(3)
a.markdown('<div class="card"><h4>Who has the problem</h4><p>Farmers with 3–10 HP PM-KUSUM solar pumps. '
           'Haryana has 1.58 lakh+ solar pumps installed (July 2025 media report).</p></div>', unsafe_allow_html=True)
b.markdown('<div class="card"><h4>What goes wrong</h4><p>A pipe restriction or low water level cuts water '
           'delivery while the pump keeps running.</p></div>', unsafe_allow_html=True)
c.markdown('<div class="card"><h4>The RMS gap</h4><p>RMS monitoring reports power, water output and location '
           'every 15 minutes, but not <i>why</i> the flow drops. Loss figures will be measured in a farmer survey '
           'and pilot.</p></div>', unsafe_allow_html=True)

# ------------------------------------------------------------ status banner
st.markdown('<div class="section">Live demonstration</div>', unsafe_allow_html=True)
st.markdown(f"""
<div class="status" style="border-color:{colour}; background:{colour}22;">
<div class="t" style="color:{colour};">{P['status']}: {scenario}</div>
<div class="s">What we see: {P['seen']}</div>
<div class="a">Suggested action: {P['action']}</div>
</div>
""", unsafe_allow_html=True)

d_i = (D["irms"] - normal_i) / normal_i * 100
d_txt = "Reference value" if scenario == NAMES[0] else f"{d_i:+.0f}% current vs normal"
kpis = [("Voltage RMS", f"{D['vrms']:.2f}", "V", ""), ("Current RMS", f"{D['irms']:.2f}", "A", d_txt),
        ("Apparent power", f"{power:.1f}", "VA", ""), ("Current crest factor", f"{D['crest']:.2f}", "", ""),
        ("Spectral distortion", f"{D['sindex']:.0f}", "%", "Illustrative index")]
for col, (k, val, u, d) in zip(st.columns(5), kpis):
    col.markdown(f'<div class="kpi"><div class="k">{k}</div><div class="v">{val}<span class="u">{u}</span></div>'
                 f'<div class="d" style="color:{MUTED}">{d or "Synthetic value"}</div></div>',
                 unsafe_allow_html=True)


def style(fig, height):
    fig.update_layout(template="plotly_dark", height=height, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(9,25,42,.75)", font=dict(color=TEXT, size=15),
                      margin=dict(l=10, r=10, t=45, b=10), legend=dict(orientation="h", y=1.15, font=dict(size=15)))
    fig.update_xaxes(gridcolor="#1a3a55", tickfont=dict(color=TEXT, size=14), title_font=dict(color=TEXT, size=15))
    fig.update_yaxes(gridcolor="#1a3a55", tickfont=dict(color=TEXT, size=14), title_font=dict(color=TEXT, size=15))
    return fig


t, v, i = D["t"], D["v"], D["i"]
st.markdown('<div class="section">Signal analysis</div>', unsafe_allow_html=True)
wf = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1,
                   subplot_titles=("Voltage waveform", "Current waveform"))
wf.add_trace(go.Scatter(x=t * 1000, y=v, name="Voltage (V)", line=dict(color=V_COL, width=2.4)), 1, 1)
wf.add_trace(go.Scatter(x=t * 1000, y=i, name="Current (A)",
                        line=dict(color=I_COL if P["level"] == "ok" else colour, width=2.4)), 2, 1)
wf.update_yaxes(title_text="Volts (illustrative)", row=1, col=1)
wf.update_yaxes(title_text="Amps (illustrative)", row=2, col=1)
wf.update_xaxes(title_text="Time (ms)", row=2, col=1)
wf.update_annotations(font=dict(color=TEXT, size=16))
st.plotly_chart(style(wf, 470), width="stretch")

freqs, spec = D["freqs"], D["spec"]
mask = freqs <= 400
fft = go.Figure(go.Scatter(x=freqs[mask], y=spec[mask], mode="lines", fill="tozeroy",
                           line=dict(color=SUN, width=2), name="Current spectrum"))
fft.add_annotation(x=50, y=float(spec[mask].max()), text="50 Hz supply", showarrow=True, ax=60, ay=-5,
                   font=dict(color=OK, size=15), arrowcolor=OK)
k250 = (freqs > 240) & (freqs < 260)
fft.add_annotation(x=250, y=float(spec[k250].max()), text="250 Hz harmonic", showarrow=True, ax=60, ay=-30,
                   font=dict(color=MUTED, size=15), arrowcolor=MUTED)
fft.update_xaxes(title_text="Frequency (Hz)")
fft.update_yaxes(title_text="Magnitude (illustrative)")
fft.update_layout(title="Current frequency spectrum (FFT)", title_font=dict(size=18, color=TEXT))
st.plotly_chart(style(fft, 340), width="stretch")

# --------------------------------------------- RMS view vs Guardian view
st.markdown('<div class="section">What RMS telemetry sees vs what Guardian adds</div>', unsafe_allow_html=True)
l, r = st.columns(2)
l.markdown(f'<div class="card"><h4>Existing RMS view (every 15 min)</h4>'
           f'<p>Power: <b>{power:.1f} VA</b><br>Current: <b>{D["irms"]:.2f} A</b><br>'
           f'Cause of any drop: <b style="color:{WARN}">not visible</b></p></div>', unsafe_allow_html=True)
r.markdown(f'<div class="card"><h4>Suryajal Guardian view</h4>'
           f'<p>Signal pattern: <b>{P["pattern"]}</b><br>Spectral distortion: <b>{D["sindex"]:.0f}%</b><br>'
           f'Indication: <b style="color:{colour}">{P["status"]}</b></p></div>', unsafe_allow_html=True)

# ------------------------------------------------------- all conditions
st.markdown('<div class="section">All conditions at a glance</div>', unsafe_allow_html=True)
rows = ""
for n, p in PROFILES.items():
    dd = build(n)
    rows += (f"<tr><td style='padding:8px 10px'><b>{n}</b></td>"
             f"<td style='padding:8px 10px'>{dd['irms']:.2f} A</td>"
             f"<td style='padding:8px 10px'>{dd['sindex']:.0f}%</td>"
             f"<td style='padding:8px 10px'>{p['pattern']}</td>"
             f"<td style='padding:8px 10px;color:{LEVEL_COLOUR[p['level']]};font-weight:700'>{p['status']}</td></tr>")
st.markdown(f'<div class="card"><table style="width:100%;border-collapse:collapse;color:{TEXT};font-size:1.05rem">'
            f'<tr style="color:{MUTED};text-align:left"><th style="padding:8px 10px">Condition</th>'
            f'<th style="padding:8px 10px">Current RMS</th><th style="padding:8px 10px">Spectral index</th>'
            f'<th style="padding:8px 10px">Pattern</th><th style="padding:8px 10px">Status</th></tr>{rows}</table>'
            f'<div style="color:{MUTED};font-size:.9rem;margin-top:8px">Rule-based explanatory text for the demo, '
            f'not an AI model output. Values are synthetic.</div></div>', unsafe_allow_html=True)

# ------------------------------------------------------------- how it works
st.markdown('<div class="section">How Suryajal Guardian works</div>', unsafe_allow_html=True)
st.markdown("""
<div class="flow">
<div class="box"><b>Voltage and current sensors</b><span>Sample the pump's electrical signal</span></div><div class="arr">▶</div>
<div class="box"><b>ESP32 edge node</b><span>Signal acquisition and DSP on the device</span></div><div class="arr">▶</div>
<div class="box"><b>Feature extraction</b><span>RMS, crest factor, FFT and STFT features</span></div><div class="arr">▶</div>
<div class="box"><b>Lightweight ML (proposed)</b><span>Random Forest or XGBoost flags abnormal hydraulic load</span></div><div class="arr">▶</div>
<div class="box"><b>Edge anomaly indication</b><span>Pump condition shown and alert raised</span></div>
</div>
""", unsafe_allow_html=True)
st.caption("Core idea: a retrofit layer over existing RMS monitoring. Flow and pressure sensors are used only to "
           "validate the model on the rig; the deployed device needs electrical sensing only.")

# ----------------------------------------------------------- plan and ask
st.markdown('<div class="section">Plan and ask</div>', unsafe_allow_html=True)
pl, pr = st.columns(2)
pl.markdown("""
<div class="card"><h4>Goal: a validated 24V rig in 3 months</h4>
<ul>
<li>Build a controlled 24V DC pump rig with tank, pipes and valves.</li>
<li>Create the conditions shown here (normal, low water, restriction) and record voltage and current.</li>
<li>Train a lightweight model and measure precision and recall against flow and pressure readings.</li>
<li>Visit PM-KUSUM pumps in Karnal for a field study.</li>
</ul></div>
""", unsafe_allow_html=True)
budget = [("Materials and components", "ESP32, current and voltage sensors, flow and pressure sensors", 2500),
          ("Fabrication and plumbing", "24V DC pump, water tanks, pipe fittings and valves", 3800),
          ("Testing and enclosure", "IP-rated box, custom PCB prototyping, lab calibration", 1700),
          ("Travel and field visits", "Site visits to PM-KUSUM pumps in Karnal", 1000)]
brow = "".join(f"<tr><td style='padding:6px 8px'><b>{h}</b><br><span style='color:{MUTED};font-size:.9rem'>{d}</span></td>"
               f"<td style='padding:6px 8px;text-align:right'>₹{a:,}</td></tr>" for h, d, a in budget)
pr.markdown(f'<div class="card"><h4>Prototype budget: ₹{sum(x[2] for x in budget):,} (no salaries)</h4>'
            f'<table style="width:100%;border-collapse:collapse;color:{TEXT};font-size:1.05rem">{brow}</table>'
            f'<div style="color:{MUTED};font-size:.95rem;margin-top:8px">Also needed: HAREDA pilot introduction, '
            f'industry mentorship and incubator lab access.</div></div>', unsafe_allow_html=True)

# ---------------------------------------------------------------- data/export
st.markdown('<div class="section">Demonstration data</div>', unsafe_allow_html=True)
df = pd.DataFrame({"Time (ms)": t * 1000, "Voltage (V)": v, "Current (A)": i})
st.download_button("Download synthetic signal data (CSV)", df.to_csv(index=False).encode("utf-8"),
                   file_name="suryajal_guardian_synthetic_demo_data.csv", mime="text/csv")
st.caption("Project presentation dashboard · SIET Nilokheri · Electronics & Communication Engineering")

# ------------------------------------------------------------------ auto demo
if auto:
    time.sleep(6)
    st.session_state.pending = NAMES[(NAMES.index(scenario) + 1) % len(NAMES)]
    st.rerun()
