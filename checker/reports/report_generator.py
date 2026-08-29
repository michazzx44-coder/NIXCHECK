"""
Генератор отчётов — TXT и HTML.
Содержит только техническую информацию о подозрительных файлах и процессах.
"""
import time
from datetime import datetime
from pathlib import Path
from typing import Union


def _format_timestamp(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%d.%m.%Y %H:%M:%S")


def generate_txt(scan_data: dict, output_path: Union[str, Path]) -> str:
    """Генерирует текстовый отчёт. Возвращает путь к файлу."""
    lines = [
        "=" * 60,
        "        ОТЧЁТ АНТИЧИТ-ЧЕКЕРА",
        "=" * 60,
        f"Дата и время:     {_format_timestamp(scan_data['timestamp'])}",
        f"Игра:             {scan_data['game'].upper()}",
        f"Тип проверки:     {scan_data['scan_type']}",
        f"Длительность:     {scan_data['duration']:.1f} сек",
        f"Файлов проверено: {scan_data['files_scanned']}",
        f"Процессов:        {scan_data['procs_scanned']}",
        f"Найдено объектов: {scan_data['suspicious_count']}",
        f"Статус:           {scan_data['status']}",
        f"Уровень риска:    {scan_data['risk_score']}",
        "",
    ]

    items = scan_data.get("items", [])
    if not items:
        lines.append("Подозрительных объектов не найдено.")
    else:
        lines.append("-" * 60)
        lines.append("НАЙДЕННЫЕ ОБЪЕКТЫ:")
        lines.append("-" * 60)
        for idx, item in enumerate(items, 1):
            lines += [
                f"\n[{idx}] {item['type'].upper()}: {item['name']}",
                f"    Путь:     {item['path']}",
                f"    Причина:  {item['reason']}",
                f"    Риск:     {item['risk_level']}",
            ]
            details = item.get("details", {})
            if details.get("signature"):
                sig = details["signature"]
                lines.append(f"    Подпись:  {'Подписан' if sig.get('signed') else 'НЕ подписан'}")
                if sig.get("signer"):
                    lines.append(f"    Издатель: {sig['signer']}")
            if details.get("pid"):
                lines.append(f"    PID:      {details['pid']}")
            if details.get("exe"):
                lines.append(f"    EXE:      {details['exe']}")
            if details.get("sha256"):
                lines.append(f"    SHA-256:  {details['sha256']}")

    lines += [
        "",
        "=" * 60,
        "Отчёт сгенерирован автоматически. Только технические данные.",
        "Личные файлы и пароли НЕ проверяются и НЕ сохраняются.",
        "=" * 60,
    ]

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return str(output_path)


def generate_html(scan_data: dict, output_path: Union[str, Path]) -> str:
    """Генерирует HTML-отчёт. Возвращает путь к файлу."""
    status = scan_data["status"]
    status_color = {"ЧИСТО": "#4caf50", "ТРЕБУЕТСЯ ПРОВЕРКА": "#ff9800", "ПОДОЗРИТЕЛЬНО": "#f44336"}.get(status, "#fff")
    risk_colors = {"critical": "#f44336", "high": "#ff5722", "medium": "#ff9800", "low": "#8bc34a"}

    items = scan_data.get("items", [])
    rows = ""
    for item in items:
        rc = risk_colors.get(item["risk_level"], "#ccc")
        sig = item.get("details", {}).get("signature", {})
        signed_text = "Подписан" if sig.get("signed") else ("Нет подписи" if sig.get("signed") is False else "—")
        rows += f"""
        <tr>
            <td>{item['type'].upper()}</td>
            <td style="word-break:break-all">{item['name']}</td>
            <td style="word-break:break-all;font-size:0.85em">{item['path']}</td>
            <td>{item['reason']}</td>
            <td><span class="badge" style="background:{rc}">{item['risk_level'].upper()}</span></td>
            <td>{signed_text}</td>
        </tr>"""

    html = f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>Отчёт Античит-Чекера</title>
<style>
  body{{font-family:'Segoe UI',sans-serif;background:#1a1a2e;color:#e0e0e0;margin:0;padding:20px}}
  .container{{max-width:1100px;margin:0 auto}}
  h1{{color:#7c4dff;text-align:center}}
  .summary{{display:flex;flex-wrap:wrap;gap:16px;margin:20px 0}}
  .card{{background:#16213e;border-radius:8px;padding:16px 24px;flex:1;min-width:160px}}
  .card .label{{font-size:0.8em;color:#888;margin-bottom:4px}}
  .card .value{{font-size:1.4em;font-weight:bold}}
  .status-badge{{display:inline-block;padding:8px 20px;border-radius:20px;font-weight:bold;
    background:{status_color};color:#fff;font-size:1.1em}}
  table{{width:100%;border-collapse:collapse;margin-top:20px;background:#16213e;border-radius:8px;overflow:hidden}}
  th{{background:#0f3460;color:#e0e0e0;padding:12px;text-align:left;font-size:0.9em}}
  td{{padding:10px 12px;border-bottom:1px solid #1a1a2e;font-size:0.88em;vertical-align:top}}
  tr:hover{{background:#1a1a4e}}
  .badge{{padding:3px 10px;border-radius:12px;color:#fff;font-size:0.8em;font-weight:bold}}
  .footer{{text-align:center;margin-top:30px;color:#555;font-size:0.8em}}
  .empty{{text-align:center;padding:40px;color:#4caf50;font-size:1.2em}}
</style>
</head>
<body>
<div class="container">
  <h1>🛡 Отчёт Античит-Чекера</h1>
  <div style="text-align:center;margin-bottom:20px">
    <span class="status-badge">{status}</span>
  </div>
  <div class="summary">
    <div class="card"><div class="label">Игра</div><div class="value">{scan_data['game'].upper()}</div></div>
    <div class="card"><div class="label">Тип</div><div class="value">{scan_data['scan_type']}</div></div>
    <div class="card"><div class="label">Дата</div><div class="value" style="font-size:1em">{_format_timestamp(scan_data['timestamp'])}</div></div>
    <div class="card"><div class="label">Файлов</div><div class="value">{scan_data['files_scanned']}</div></div>
    <div class="card"><div class="label">Процессов</div><div class="value">{scan_data['procs_scanned']}</div></div>
    <div class="card"><div class="label">Найдено</div><div class="value" style="color:#f44336">{scan_data['suspicious_count']}</div></div>
    <div class="card"><div class="label">Риск-очки</div><div class="value">{scan_data['risk_score']}</div></div>
    <div class="card"><div class="label">Время</div><div class="value">{scan_data['duration']:.1f}с</div></div>
  </div>
  {'<table><thead><tr><th>Тип</th><th>Имя</th><th>Путь</th><th>Причина</th><th>Риск</th><th>Подпись</th></tr></thead><tbody>' + rows + '</tbody></table>' if items else '<div class="empty">✅ Подозрительных объектов не найдено</div>'}
  <div class="footer">
    Отчёт сгенерирован автоматически. Личные файлы и пароли НЕ проверяются и НЕ сохраняются.
  </div>
</div>
</body>
</html>"""

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    return str(output_path)
