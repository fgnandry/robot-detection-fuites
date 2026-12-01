"""Génération du rapport HTML des fuites, triées par coût décroissant."""
import html
import os
from datetime import datetime
from typing import Iterable, Tuple

from .cost import CostParameters, annual_cost_eur, priority
from .database import LeakRecord

_COLORS = {'haute': '#c0392b', 'moyenne': '#d68910', 'basse': '#27864a'}


def _eur(value: float) -> str:
    return f'{value:,.0f} €'.replace(',', ' ')


def build_report(leaks: Iterable[LeakRecord], params: CostParameters,
                 title: str = 'Rapport de fuites d\'air comprimé') -> Tuple[str, float, int]:
    """Renvoie (html, coût total annuel en €, nombre de fuites)."""
    rows = []
    for leak in leaks:
        cost = annual_cost_eur(leak.flow_l_min, params)
        rows.append((cost, priority(cost, params), leak))
    rows.sort(key=lambda r: r[0], reverse=True)
    total = sum(r[0] for r in rows)
    total_flow = sum(r[2].flow_l_min for r in rows)

    lines = []
    for cost, prio, leak in rows:
        photo = (f'<a href="{html.escape(leak.image_path)}">photo</a>'
                 if leak.image_path else '—')
        lines.append(
            '<tr>'
            f'<td>{html.escape(leak.id)}</td>'
            f'<td>{html.escape(leak.inspection_point)}</td>'
            f'<td>x {leak.x:.1f} · y {leak.y:.1f} · z {leak.z:.1f}</td>'
            f'<td class="n">{leak.flow_l_min:.1f}</td>'
            f'<td class="n">{_eur(cost)}</td>'
            f'<td><span class="p" style="background:{_COLORS[prio]}">{prio}</span></td>'
            f'<td class="n">{leak.times_seen}</td>'
            f'<td>{html.escape(leak.first_seen)}</td>'
            f'<td>{photo}</td>'
            '</tr>')

    body = '\n'.join(lines) if lines else '<tr><td colspan="9">Aucune fuite ouverte.</td></tr>'
    generated = datetime.now().strftime('%d/%m/%Y %H:%M')
    doc = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<style>
 body {{ font-family: system-ui, sans-serif; margin: 2rem; color: #222; }}
 .kpi {{ display: flex; gap: 1rem; flex-wrap: wrap; margin: 1rem 0 2rem; }}
 .kpi div {{ border: 1px solid #ddd; border-radius: 8px; padding: .8rem 1.2rem; }}
 .kpi b {{ display: block; font-size: 1.6rem; }}
 table {{ border-collapse: collapse; width: 100%; }}
 th, td {{ border-bottom: 1px solid #e5e5e5; padding: .5rem; text-align: left; }}
 td.n {{ text-align: right; font-variant-numeric: tabular-nums; }}
 .p {{ color: #fff; border-radius: 4px; padding: .1rem .5rem; }}
 small {{ color: #666; }}
</style></head><body>
<h1>{html.escape(title)}</h1>
<small>Généré le {generated} — {params.hours_per_year:.0f} h/an sous pression,
{params.specific_energy_kwh_per_nm3:.3f} kWh/Nm³, {params.electricity_price_eur_per_kwh:.3f} €/kWh</small>
<div class="kpi">
 <div><b>{len(rows)}</b>fuites ouvertes</div>
 <div><b>{total_flow:.0f} l/min</b>débit total perdu</div>
 <div><b>{_eur(total)}</b>coût annuel estimé</div>
</div>
<table><thead><tr><th>Fuite</th><th>Point</th><th>Position (m)</th><th>Débit (l/min)</th>
<th>Coût/an</th><th>Priorité</th><th>Vue</th><th>Depuis</th><th>Image</th></tr></thead>
<tbody>
{body}
</tbody></table>
</body></html>
"""
    return doc, total, len(rows)


def write_report(leaks: Iterable[LeakRecord], params: CostParameters, output_dir: str) -> Tuple[str, float, int]:
    """Écrit le rapport dans output_dir ; renvoie (chemin, coût total, nombre de fuites)."""
    os.makedirs(output_dir, exist_ok=True)
    doc, total, count = build_report(leaks, params)
    path = os.path.join(output_dir, f'rapport_fuites_{datetime.now():%Y%m%d_%H%M%S}.html')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)
    return path, total, count
