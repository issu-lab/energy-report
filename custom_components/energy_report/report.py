"""Monthly report rendering for Energy Report."""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

from .models import MonthRecord

GITHUB_URL = "https://github.com/issu-lab/energy-report"
LOGO_URL = (
    "https://raw.githubusercontent.com/issu-lab/energy-report/main/assets/"
    "issu-lab-wordmark-nodus-magenta-high-resolution.png"
)


@dataclass(frozen=True)
class RenderedReport:
    title: str
    message: str
    html: str | None = None


def render_monthly_report(
    name: str,
    record: MonthRecord,
    previous: MonthRecord | None,
    annual_kwh: float,
    language: str = "en",
    history: list[MonthRecord] | None = None,
) -> RenderedReport:
    """Render portable plain text with Unicode icons."""
    italian = language.lower().startswith("it")
    month_name = f"{record.month:02d}/{record.year}"
    labels = (
        {
            "consumption": "Consumo",
            "previous": "Mese precedente",
            "annual": "Totale annuale",
            "coverage": "Copertura dati",
            "reconstructed": "Ricostruita da potenza",
            "tariff": "Tariffa",
            "cost": "Costo totale",
            "warning": "Da verificare",
            "gap": "lacuna",
            "excluded": "incrementi esclusi",
            "coverage_warning": "copertura incompleta",
        }
        if italian
        else {
            "consumption": "Consumption",
            "previous": "Previous month",
            "annual": "Annual total",
            "coverage": "Data coverage",
            "reconstructed": "Reconstructed from power",
            "tariff": "Tariff",
            "cost": "Total cost",
            "warning": "Check required",
            "gap": "gap",
            "excluded": "excluded increments",
            "coverage_warning": "incomplete coverage",
        }
    )
    lines = [
        f"⚡ ENERGY REPORT · {name}",
        f"📅 {month_name}",
        f"📊 {labels['consumption']}: {record.total_kwh:.2f} kWh",
    ]
    if previous is not None:
        difference = record.total_kwh - previous.total_kwh
        percentage = None if previous.total_kwh == 0 else difference / previous.total_kwh * 100
        comparison = f"{difference:+.2f} kWh"
        if percentage is not None:
            comparison += f" · {percentage:+.1f}%"
        lines.append(f"↔️ {labels['previous']}: {comparison}")
    lines.append(f"📈 {labels['annual']}: {annual_kwh:.2f} kWh")
    lines.append(f"✅ {labels['coverage']}: {record.coverage_percent:.1f}%")
    if record.reconstructed_kwh > 0:
        lines.append(f"🔄 {labels['reconstructed']}: {record.reconstructed_kwh:.2f} kWh")
    lines.extend(
        [
            f"💶 {labels['tariff']}: {record.tariff_per_kwh:.4f} {record.currency}/kWh",
            f"💰 {labels['cost']}: {record.cost:.2f} {record.currency}",
        ]
    )
    warnings: list[str] = []
    if record.unknown_seconds > 0:
        warnings.append(f"{labels['gap']}: {record.unknown_seconds / 60:.0f} min")
    if record.excluded_kwh > 0:
        warnings.append(f"{labels['excluded']}: {record.excluded_kwh:.2f} kWh")
    if record.coverage_percent < 99.5 and record.unknown_seconds == 0:
        warnings.append(
            f"{labels['coverage_warning']}: {record.coverage_percent:.1f}%"
        )
    if warnings:
        lines.append(f"⚠️ {labels['warning']}: " + "; ".join(warnings))
    title = f"Energy Report · {name} · {month_name}"
    return RenderedReport(
        title=title,
        message="\n".join(lines),
        html=_render_monthly_html(
            name,
            record,
            previous,
            annual_kwh,
            italian,
            history or [record],
        ),
    )


def _consumption_color(value: float, minimum: float, maximum: float) -> str:
    """Interpolate green through amber and red to violet across the period."""
    palette = ((30, 147, 84), (229, 176, 39), (224, 67, 80), (155, 0, 159))
    if minimum == maximum:
        return "#1e9354"
    position = (value - minimum) / (maximum - minimum) * (len(palette) - 1)
    index = min(int(position), len(palette) - 2)
    fraction = position - index
    return "#" + "".join(
        f"{round(start + (end - start) * fraction):02x}"
        for start, end in zip(palette[index], palette[index + 1])
    )


def _render_monthly_html(
    name: str,
    record: MonthRecord,
    previous: MonthRecord | None,
    annual_kwh: float,
    italian: bool,
    history: list[MonthRecord],
) -> str:
    """Render a self-contained, email-client-friendly HTML report."""
    months = (
        ("Gen", "Feb", "Mar", "Apr", "Mag", "Giu", "Lug", "Ago", "Set", "Ott", "Nov", "Dic")
        if italian
        else ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    )
    month_names = (
        ("gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre")
        if italian
        else ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
    )
    labels = (
        {
            "monthly": "Report mensile",
            "heading": f"Il tuo consumo di {month_names[record.month - 1]}",
            "summary": "Riepilogo energetico",
            "energy": "Energia consumata",
            "cost": "Costo energia stimato",
            "compared": "rispetto al mese precedente",
            "tariff": "Tariffa",
            "trend": "Andamento dei consumi",
            "trend_note": f"Gennaio–{month_names[record.month - 1]} {record.year} · valori mensili in kWh",
            "annual": f"Consumo {record.year}",
            "average": "Media mensile",
            "period": "Periodo",
            "coverage": "Copertura dati",
            "reconstructed": "Energia ricostruita",
            "quality": "Qualità dei dati",
            "complete": "Completa",
            "attention": "Da verificare",
            "disclaimer": "ha elaborato questo riepilogo dai dati registrati in Home Assistant. Il costo indicato considera esclusivamente energia × tariffa configurata e non sostituisce la fattura del fornitore.",
            "excluded": "esclusi sono registrati nella diagnostica.",
        }
        if italian
        else {
            "monthly": "Monthly report",
            "heading": f"Your {month_names[record.month - 1]} consumption",
            "summary": "Energy summary",
            "energy": "Energy consumed",
            "cost": "Estimated energy cost",
            "compared": "compared with the previous month",
            "tariff": "Tariff",
            "trend": "Consumption trend",
            "trend_note": f"January–{month_names[record.month - 1]} {record.year} · monthly values in kWh",
            "annual": f"{record.year} consumption",
            "average": "Monthly average",
            "period": "Period",
            "coverage": "Data coverage",
            "reconstructed": "Reconstructed energy",
            "quality": "Data quality",
            "complete": "Complete",
            "attention": "Check required",
            "disclaimer": "generated this summary from data recorded in Home Assistant. The estimated cost only includes energy × configured tariff and is not a supplier invoice.",
            "excluded": "excluded are recorded in diagnostics.",
        }
    )
    ordered = sorted(
        (item for item in history if item.year == record.year and item.month <= record.month),
        key=lambda item: item.month,
    )
    def display_number(value: float, precision: int = 2) -> str:
        result = f"{value:.{precision}f}"
        return result.replace(".", ",") if italian else result

    currency = "€" if italian and record.currency == "EUR" else escape(record.currency)
    minimum = min((item.total_kwh for item in ordered), default=0.0)
    maximum = max((item.total_kwh for item in ordered), default=0.0)
    chart_rows = "".join(
        (
            '<tr><td style="width:29px;padding:8px 8px 4px 0;color:#6f6878;font-size:12px;">'
            f"{months[item.month - 1]}</td>"
            '<td style="padding:8px 8px;"><div style="height:9px;background:#eee9f2;border-radius:8px;overflow:hidden;">'
            f'<div style="width:{item.total_kwh / (maximum or 1.0) * 100:.1f}%;height:9px;background-color:{_consumption_color(item.total_kwh, minimum, maximum)};border-radius:8px;"></div>'
            '</div></td><td style="width:66px;padding:8px 0 4px 8px;text-align:right;color:#514a59;font-size:12px;">'
            f"{display_number(item.total_kwh)}</td></tr>"
        )
        for item in ordered
    )
    difference = None if previous is None else record.total_kwh - previous.total_kwh
    percentage = (
        None
        if previous is None or previous.total_kwh == 0
        else difference / previous.total_kwh * 100
    )
    comparison = ""
    if difference is not None:
        comparison = f"{difference:+.2f} kWh"
        if percentage is not None:
            percentage_text = f"{percentage:+.1f}"
            comparison = (percentage_text.replace(".", ",") if italian else percentage_text) + "%"
        if previous is not None:
            month = month_names[previous.month - 1]
            comparison += f" rispetto a {month}" if italian else f" compared with {month}"
    warning_parts = []
    if record.unknown_seconds > 0:
        warning_parts.append(f"{record.unknown_seconds / 60:.0f} min")
    if record.excluded_kwh > 0:
        warning_parts.append(f"{record.excluded_kwh:.2f} kWh")
    quality = labels["complete"] if not warning_parts else labels["attention"]
    average = annual_kwh / len(ordered) if ordered else annual_kwh
    period = f"01/{record.month:02d}/{record.year}–{record.period_end[8:10]}/{record.month:02d}/{record.year}"
    diagnostic_note = (
        f" {record.excluded_kwh:.2f} kWh {labels['excluded']}"
        if record.excluded_kwh > 0
        else ""
    )
    return f"""
<style>
@media only screen and (max-width: 520px) {{
  .er-wrapper {{ padding: 12px 0 !important; }}
  .er-section {{ padding-left: 20px !important; padding-right: 20px !important; }}
  .er-metric {{ display: block !important; width: auto !important; }}
  .er-metric-gap {{ display: block !important; width: auto !important; height: 12px !important; }}
}}
</style>
<div class="er-wrapper" style="margin:0;padding:24px 8px;background:#f8f6fa;font-family:Arial,Helvetica,sans-serif;color:#252232;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:640px;margin:0 auto;background:#ffffff;border-radius:22px;overflow:hidden;">
    <tr><td class="er-section" bgcolor="#7130a0" style="padding:28px 30px 24px;color:#ffffff;background-color:#7130a0;background-image:linear-gradient(135deg,#332048 0%,#7130a0 58%,#b43792 100%);">
      <table role="presentation" width="100%"><tr><td style="color:#ffffff;font-size:14px;font-weight:500;"><span aria-hidden="true" style="display:inline-block;width:20px;height:10px;border:2px solid #fff;border-bottom:0;border-radius:20px 20px 0 0;text-align:center;vertical-align:middle;"><span style="display:inline-block;width:10px;height:5px;border:2px solid #fff;border-bottom:0;border-radius:10px 10px 0 0;vertical-align:top;margin-top:3px;"></span></span>&nbsp;&nbsp; Energy Report</td><td style="color:#ffffff;text-align:right;font-size:12px;line-height:1.5;">{labels['monthly']}<br><strong style="color:#ffffff;">{month_names[record.month - 1].capitalize()} {record.year}</strong></td></tr></table>
      <h1 style="margin:34px 0 5px;color:#ffffff;font-size:24px;line-height:1.2;font-weight:500;">{labels['heading']}</h1>
      <p style="margin:0;font-size:14px;opacity:.85;">{labels['summary']} · {escape(name)}</p>
    </td></tr>
    <tr><td class="er-section" style="padding:28px 30px 30px;">
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="table-layout:fixed;"><tr>
        <td class="er-metric" valign="top" style="padding:17px 18px;background:#f5f1f8;border-radius:14px;">
          <div style="font-size:12px;color:#6f6878;">{labels['energy']}</div><div style="margin-top:7px;font-size:27px;font-weight:500;line-height:1.1;">{display_number(record.total_kwh)}&nbsp;<span>kWh</span></div><div style="margin-top:6px;color:#8a347a;font-size:12px;">{comparison}</div>
        </td><td class="er-metric-gap" width="14" style="width:14px;min-width:14px;font-size:1px;">&nbsp;</td>
        <td class="er-metric" valign="top" style="padding:17px 18px;background:#f5f1f8;border-radius:14px;">
          <div style="font-size:12px;color:#6f6878;">{labels['cost']}</div><div style="margin-top:7px;font-size:27px;font-weight:500;line-height:1.1;">{display_number(record.cost)}&nbsp;<span>{currency}</span></div><div style="margin-top:6px;color:#8a347a;font-size:12px;">{labels['tariff']} {display_number(record.tariff_per_kwh, 4).rstrip("0").rstrip(",.")} {currency}/kWh</div>
        </td>
      </tr></table>
      <h2 style="margin:28px 0 4px;font-size:16px;font-weight:500;">{labels['trend']}</h2><p style="margin:0 0 18px;color:#766f7d;font-size:12px;">{labels['trend_note']}</p>
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0">{chart_rows}</table>
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:24px;background:#f8f6f9;border-radius:14px;"><tr>
        <td width="50%" style="padding:15px 17px;"><span style="display:block;color:#786f80;font-size:11px;">{labels['annual']}</span><strong style="display:block;margin-top:5px;font-size:18px;">{annual_kwh:.2f} kWh</strong></td>
        <td width="50%" style="padding:15px 17px;border-left:1px solid #e8e2eb;"><span style="display:block;color:#786f80;font-size:11px;">{labels['average']}</span><strong style="display:block;margin-top:5px;font-size:18px;">{average:.2f} kWh</strong></td>
      </tr></table>
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-top:22px;border-top:1px solid #e9e4ec;font-size:12px;">
        <tr><td style="padding:14px 0 6px;color:#746d7a;">{labels['period']}</td><td style="padding:14px 0 6px;text-align:right;font-weight:bold;">{period}</td></tr>
        <tr><td style="padding:6px 0;color:#746d7a;">{labels['coverage']}</td><td style="padding:6px 0;text-align:right;font-weight:bold;">{record.coverage_percent:.1f}%</td></tr>
        <tr><td style="padding:6px 0;color:#746d7a;">{labels['reconstructed']}</td><td style="padding:6px 0;text-align:right;font-weight:bold;">{record.reconstructed_kwh:.2f} kWh</td></tr>
        <tr><td style="padding:6px 0;color:#746d7a;">{labels['quality']}</td><td style="padding:6px 0;text-align:right;font-weight:bold;color:#267151;">● {quality}</td></tr>
      </table>
    </td></tr>
    <tr><td class="er-section" style="padding:18px 30px 22px;background:#f7f4f8;color:#756e7c;font-size:11px;line-height:1.5;">
      <strong style="color:#4c4652;">Energy Report</strong> {labels['disclaimer']}{diagnostic_note}
      <div style="margin-top:18px;padding-top:17px;border-top:1px solid #e4dfe7;text-align:center;"><a href="{GITHUB_URL}" style="text-decoration:none;"><img src="{LOGO_URL}" width="168" alt="iSSU Lab" style="display:inline-block;width:168px;max-width:46%;height:auto;border:0;"></a></div>
    </td></tr>
  </table>
</div>""".strip()


def render_test_report(name: str, language: str = "en") -> RenderedReport:
    """Render a clearly non-accounting test message."""
    message = (
        "✅ Energy Report è configurato correttamente. Questa è una notifica di prova senza dati di consumo reali."
        if language.lower().startswith("it")
        else "✅ Energy Report is configured correctly. This is a test notification with no real consumption data."
    )
    return RenderedReport(
        title=f"Energy Report · {name}",
        message=message,
        html=(
            '<div style="font-family:Arial,Helvetica,sans-serif;max-width:640px;'
            'margin:auto;padding:28px;border-radius:18px;background:#f5f1f8;'
            'color:#252232;border-top:6px solid #F800FF;"><h2 style="margin:0 0 12px;color:#151923;">'
            f'Energy Report · {escape(name)}</h2><p style="margin:0;">{escape(message)}</p></div>'
        ),
    )
