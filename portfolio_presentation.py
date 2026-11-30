"""Render the executive presentation without changing analytical source data."""
import json
from html import escape

SITE = "https://cynthia1915.github.io/Project-Controls-Portfolio/"
REPO = "https://github.com/Cynthia1915/Project-Controls-Portfolio"


def render(folder, title, summary, sections, model):
    tower = model["kind"] == "tower"
    name = "Residential Tower" if tower else "Hyperscale Data Center"
    case_url = f"{SITE}{folder.name}/Decision-dashboard.html"
    image = f"{SITE}{folder.name}/dashboard-preview.png"
    evidence = (
        '<a href="05_Reports/Executive_Decision_Brief.md">Decision brief</a>'
        '<a href="Validation/Baseline-longest-path.csv">Baseline path CSV</a>'
        '<a href="Validation/Recovery-A-attribution.csv">Recovery attribution CSV</a>'
        '<a href="Validation/Productivity.csv">Productivity CSV</a>'
        '<a href="01_P6_Exports/RES-TWR-BL01.xer">Baseline XER</a>'
        if tower else
        '<a href="KPI-reconciliation.csv">KPI reconciliation CSV</a>'
        '<a href="Forecast-sensitivity.csv">Forecast scenarios CSV</a>'
        '<a href="data/DC_Project_Controls_Data2.xlsx">Source workbook</a>'
        '<a href="docs/methodology.md">Methodology</a>'
    )
    if tower:
        form = """<div class="controls">
<label>Recovery case <select id="scenario"></select></label>
<label>Avoidable delay cost (USD per day) <input id="day-cost" type="number" min="0" step="any" value="10000"></label>
<label>Recovery A incremental cost (USD) <input id="a-cost" type="number" min="0" step="any" value="0"></label>
<label>Recovery B incremental cost (USD) <input id="b-cost" type="number" min="0" step="any" value="0"></label>
</div><p>Illustrative commercial inputs. Cost, crew productivity and field feasibility require independent validation.</p>
<div id="decision" class="callout" role="status"></div>"""
        section_title = "Compare handover and commercial outcomes"
    else:
        form = """<div class="controls"><label>Reporting period <select id="period"></select></label>
<label>Work package <select id="wbs"></select></label></div>
<div id="quality" class="callout" role="status"></div><div id="comparisons"></div>"""
        section_title = "Explore period and work-package performance"
    section_html = "".join(
        f'<section class="panel"><h2>{escape(heading)}</h2>{body}</section>'
        for heading, body in sections
    )
    data = json.dumps(model, ensure_ascii=True, allow_nan=False).replace("<", "\\u003c")
    document = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} | Cynthia Salloum</title>
<meta name="description" content="{escape(summary, quote=True)}">
<meta property="og:type" content="website"><meta property="og:title" content="{name} | {escape(title)}">
<meta property="og:description" content="Independent simulated case study by Cynthia Salloum. {escape(summary, quote=True)}">
<meta property="og:url" content="{case_url}"><meta property="og:image" content="{image}">
<meta property="og:image:alt" content="{name} executive portfolio dashboard preview">
<link rel="canonical" href="{case_url}"><link rel="stylesheet" href="../assets/portfolio.css">
<script src="../assets/dashboard.js" defer></script></head>
<body><a class="skip" href="#main">Skip to content</a>
<header class="mast"><div class="wrap"><a class="brand" href="../index.html">Cynthia Salloum</a>
<nav class="nav" aria-label="Case study"><a href="../index.html#projects">All projects</a><a href="#analysis">Analysis</a><a href="#evidence">Evidence</a></nav></div></header>
<section class="hero"><div class="wrap"><div class="eyebrow">{name} · Independent simulated case study</div>
<h1>{escape(title)}</h1><p>{escape(summary)}</p><div class="cluster"><a class="button" href="#analysis">Explore the analysis</a><a href="#evidence">Open supporting evidence</a></div></div></section>
<main class="wrap dash" id="main"><section class="panel" id="analysis"><h2>{section_title}</h2>
{form}<div id="metrics" class="metrics" aria-live="polite"></div><div id="chart"></div><div id="trend"></div></section>
<section class="panel" id="evidence"><h2>Methods and evidence</h2><div class="cluster">{evidence}
<a href="{REPO}/tree/main/{folder.name}">GitHub source and notes</a></div></section>
{section_html}</main>
<footer class="foot"><div class="wrap"><span>Independent engineering portfolio · Simulated project data</span><a href="../index.html">Portfolio home</a></div></footer>
<script id="model" type="application/json">{data}</script></body></html>"""
    (folder / "Decision-dashboard.html").write_text(document, encoding="utf-8")
