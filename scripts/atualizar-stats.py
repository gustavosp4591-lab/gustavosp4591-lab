#!/usr/bin/env python3
"""Regenera novo-stats.svg e novo-streak.svg do perfil com dados reais da API pública do GitHub.

Uso: python3 scripts/atualizar-stats.py [pasta-de-saida]
Sem token: usa a API pública (suficiente para repos públicos).
Com GITHUB_TOKEN no ambiente: usa o token (recomendado no Actions).
"""
import base64
import json
import os
import sys
import urllib.request
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

USER = "gustavosp4591-lab"
ACCENT = "#ff5b3b"
ACCENT_LIGHT = "#ff8a5c"
BG = "#0d1117"
BORDER = "#30363d"
BAR_BG = "#21262d"
TEXT = "#e6edf3"
MUTED = "#6e7681"
FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

LANG_LOGOS = {
    "HTML": "html5-original.svg",
    "CSS": "css3-original.svg",
    "JavaScript": "javascript-original.svg",
    "Python": "python-original.svg",
    "TSQL": "microsoftsqlserver-original.svg",
    "PLpgSQL": "microsoftsqlserver-original.svg",
    "SQL": "microsoftsqlserver-original.svg",
}
LANG_COLORS = {
    "HTML": "#e34c26", "CSS": "#563d7c", "JavaScript": "#f1e05a",
    "Python": "#3572A5", "TSQL": "#e38c00", "SQL": "#e38c00",
}


def api(path):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "readme-stats-updater"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_all():
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner")
    repos = [r for r in repos if not r.get("fork")]
    languages = Counter()
    commit_dates = []
    total_commits = 0
    for repo in repos:
        name = repo["name"]
        for lang, nbytes in api(f"/repos/{USER}/{name}/languages").items():
            # GitHub classifica .sql como TSQL/PLpgSQL; no perfil ele é SQL (SQL Server)
            if lang in ("TSQL", "PLpgSQL"):
                lang = "SQL"
            languages[lang] += nbytes
        page = 1
        while True:
            commits = api(f"/repos/{USER}/{name}/commits?per_page=100&page={page}")
            if not commits:
                break
            total_commits += len(commits)
            for c in commits:
                commit_dates.append(c["commit"]["author"]["date"][:10])
            if len(commits) < 100:
                break
            page += 1
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    prs = api(f"/search/issues?q=author:{USER}+type:pr")["total_count"]
    issues = api(f"/search/issues?q=author:{USER}+type:issue")["total_count"]
    return {
        "repos": repos, "languages": languages, "commit_dates": commit_dates,
        "total_commits": total_commits, "stars": stars, "prs": prs, "issues": issues,
    }


def logo_data_uri(logo_dir, filename):
    p = Path(logo_dir) / filename
    if not p.exists():
        return None
    return "data:image/svg+xml;base64," + base64.b64encode(p.read_bytes()).decode()


def stats_svg(data, logo_dir):
    rows = [
        ("commits", data["total_commits"]),
        ("pull requests", data["prs"]),
        ("issues", data["issues"]),
        ("stars", data["stars"]),
        ("repos", len(data["repos"])),
    ]
    top = max(v for _, v in rows) or 1
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="448" viewBox="0 0 880 448" role="img" aria-label="stats: gh api user">',
        "<title>stats: gh api user</title>",
        f'<rect x="0.5" y="0.5" width="879" height="447" rx="12" fill="{BG}" stroke="{BORDER}"/>',
        f'<rect x="24" y="25" width="10" height="10" rx="2" fill="{ACCENT}"/>',
        f'<text x="44" y="36" font-family="{FONT}" font-size="15" font-weight="bold" fill="{ACCENT}">stats</text>',
        f'<text x="100" y="36" font-family="{FONT}" font-size="13" fill="{MUTED}">gh api user</text>',
    ]
    y = 84
    for i, (label, value) in enumerate(rows):
        begin = i * 0.15
        w = int(520 * value / top)
        bar = ""
        if w > 0:
            bar = (f'<rect x="210" y="{y - 11}" width="0" height="12" rx="6" fill="{ACCENT}">'
                   f'<animate attributeName="width" from="0" to="{w}" begin="{begin + 0.1:.2f}s" dur="0.8s" fill="freeze"/></rect>')
        parts.append(
            f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur="0.4s" fill="freeze"/>'
            f'<text x="24" y="{y}" font-family="{FONT}" font-size="13.5" fill="{TEXT}">{label}</text>'
            f'<rect x="210" y="{y - 11}" width="520" height="12" rx="6" fill="{BAR_BG}"/>{bar}'
            f'<text x="746" y="{y}" font-family="{FONT}" font-size="13.5" font-weight="bold" fill="{ACCENT_LIGHT}">{value}</text></g>'
        )
        y += 30
    parts.append(f'<rect x="24" y="237" width="10" height="10" rx="2" fill="{ACCENT}"/>')
    parts.append(f'<text x="44" y="248" font-family="{FONT}" font-size="15" font-weight="bold" fill="{ACCENT}">linguagens</text>')
    parts.append(f'<text x="146" y="248" font-family="{FONT}" font-size="13" fill="{MUTED}">gh api repos/*/languages</text>')
    total_bytes = sum(data["languages"].values()) or 1
    ly = 282
    for i, (lang, nbytes) in enumerate(data["languages"].most_common(5)):
        pct = 100 * nbytes / total_bytes
        begin = 0.9 + i * 0.12
        uri = logo_data_uri(logo_dir, LANG_LOGOS.get(lang, ""))
        icon = (f'<image x="24" y="{ly - 16}" width="20" height="20" href="{uri}"/>'
                if uri else f'<circle cx="34" cy="{ly - 6}" r="8" fill="{LANG_COLORS.get(lang, ACCENT)}"/>')
        w = max(4, int(520 * pct / 100))
        parts.append(
            f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{begin:.2f}s" dur="0.4s" fill="freeze"/>'
            f'{icon}'
            f'<text x="56" y="{ly}" font-family="{FONT}" font-size="13.5" fill="{TEXT}">{lang}</text>'
            f'<rect x="210" y="{ly - 11}" width="520" height="12" rx="6" fill="{BAR_BG}"/>'
            f'<rect x="210" y="{ly - 11}" width="0" height="12" rx="6" fill="{LANG_COLORS.get(lang, ACCENT)}">'
            f'<animate attributeName="width" from="0" to="{w}" begin="{begin + 0.1:.2f}s" dur="0.8s" fill="freeze"/></rect>'
            f'<text x="746" y="{ly}" font-family="{FONT}" font-size="13.5" font-weight="bold" fill="{ACCENT_LIGHT}">{pct:.1f}%</text></g>'
        )
        ly += 34
    parts.append("</svg>")
    return "\n".join(parts)


def streak_svg(data):
    today = date.today()
    start = today - timedelta(days=364)
    counts = Counter(d for d in data["commit_dates"] if d >= start.isoformat())
    total_12m = sum(counts.values())
    active_days = sorted(counts)
    # streak atual e recorde
    best = run = 0
    prev = None
    for dstr in active_days:
        d = date.fromisoformat(dstr)
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best = max(best, run)
        prev = d
    current = 0
    cursor = today
    if cursor.isoformat() not in counts:
        cursor -= timedelta(days=1)
    while cursor.isoformat() in counts:
        current += 1
        cursor -= timedelta(days=1)
    levels = [BAR_BG, "#7a2d16", "#b23c17", "#e04e24", ACCENT]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="256" viewBox="0 0 880 256" role="img" aria-label="streak: git log --since=1.year.ago">',
        "<title>streak: git log --since=1.year.ago</title>",
        f'<rect x="0.5" y="0.5" width="879" height="255" rx="12" fill="{BG}" stroke="{BORDER}"/>',
        f'<rect x="24" y="25" width="10" height="10" rx="2" fill="{ACCENT}"/>',
        f'<text x="44" y="36" font-family="{FONT}" font-size="15" font-weight="bold" fill="{ACCENT}">streak</text>',
        f'<text x="112" y="36" font-family="{FONT}" font-size="13" fill="{MUTED}">git log --since=1.year.ago</text>',
    ]
    # grade: 53 colunas (semanas) x 7 linhas, começando no domingo
    first_sunday = start - timedelta(days=(start.weekday() + 1) % 7)
    col = 0
    d = first_sunday
    while d <= today:
        cells = []
        for row in range(7):
            day = d + timedelta(days=row)
            if day > today:
                continue
            n = counts.get(day.isoformat(), 0)
            lvl = 0 if n == 0 else 1 if n == 1 else 2 if n == 2 else 3 if n <= 4 else 4
            cells.append(f'<rect x="{24 + col * 14}" y="{64 + row * 14}" width="11" height="11" rx="2.5" fill="{levels[lvl]}"/>')
        parts.append(f'<g opacity="0"><animate attributeName="opacity" from="0" to="1" begin="{col * 0.02:.2f}s" dur="0.4s" fill="freeze"/>' + "".join(cells) + "</g>")
        d += timedelta(days=7)
        col += 1
    parts.append(f'<text x="24" y="214" font-family="{FONT}" font-size="12.5" fill="{TEXT}">{total_12m} commits nos últimos 12 meses</text>')
    parts.append(f'<text x="330" y="214" font-family="{FONT}" font-size="12.5" fill="#8b949e">streak atual: <tspan fill="{ACCENT_LIGHT}" font-weight="bold">{current} dia{"s" if current != 1 else ""}</tspan> · recorde: <tspan fill="{ACCENT_LIGHT}" font-weight="bold">{best} dias</tspan> · {len(active_days)} dias ativos</text>')
    parts.append(f'<text x="708" y="214" text-anchor="end" font-family="{FONT}" font-size="11" fill="{MUTED}">menos</text>')
    for i, c in enumerate(levels):
        parts.append(f'<rect x="{716 + i * 14}" y="204" width="11" height="11" rx="2.5" fill="{c}"/>')
    parts.append(f'<text x="788" y="214" font-family="{FONT}" font-size="11" fill="{MUTED}">mais</text>')
    parts.append(f'<text x="24" y="238" font-family="{FONT}" font-size="11" fill="{MUTED}">grade montada dos commits reais dos {len(data["repos"])} repositórios públicos · atualizado em {today.strftime("%d/%m/%Y")}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def main():
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("assets")
    logo_dir = out_dir / "logos"
    if not logo_dir.exists():
        logo_dir = Path(__file__).resolve().parent.parent / "assets" / "logos"
    data = fetch_all()
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "novo-stats.svg").write_text(stats_svg(data, logo_dir), encoding="utf-8")
    (out_dir / "novo-streak.svg").write_text(streak_svg(data), encoding="utf-8")
    print(f"OK: {data['total_commits']} commits, {len(data['repos'])} repos, "
          f"{data['stars']} stars, linguagens={dict(data['languages'].most_common(5))}")


if __name__ == "__main__":
    main()
