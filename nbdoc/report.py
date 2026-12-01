"""Accessible text and notebook views over the same diagnostic data."""
from html import escape
import os
import sys

LABELS = {
    "name": ("Check variable", "warning"), "file": ("Missing file", "error"),
    "gpu": ("GPU requested", "info"), "drive": ("Drive path", "info"),
    "pip": ("Kernel install", "warning"), "magic": ("Kernel command", "info"),
    "order": ("Cell order", "warning"), "syntax": ("Python syntax", "error"),
    "version": ("Package version", "warning"), "dependency": ("Check import", "warning"),
}
COLORS = {"error": ("31", "#9f231c"), "warning": ("33", "#754400"), "info": ("36", "#155574")}


class Report(dict):
    def terminal(self, color=None):
        if color is None:
            color = sys.stdout.isatty() and "NO_COLOR" not in os.environ and os.getenv("TERM") != "dumb"

        def paint(text, code):
            return f"\033[{code}m{text}\033[0m" if color else text

        findings = self["findings"]
        score = self["score"]
        filled = score // 10
        meter = "[" + "=" * filled + "." * (10 - filled) + "]"
        lines = [paint("Notebook health", "1") + f"   {score}/100   {meter}",
                 f"{len(findings)} findings" if findings else paint("PASS  No issues detected by static checks.", "32")]
        for item in findings:
            label, level = LABELS[item["rule"]]
            title = f"{level.upper()}  |  Cell {item['cell']}  |  {label}"
            lines.extend(["", paint(title, COLORS[level][0]), "  " + item["message"]])
        return "\n".join(lines)

    def _repr_html_(self):
        rows = []
        for item in self["findings"]:
            label, level = LABELS[item["rule"]]
            rows.append(f'<div style="border-left:4px solid {COLORS[level][1]};padding:6px 12px;margin:12px 0">'
                        f'<b style="color:{COLORS[level][1]}">{level.upper()} · Cell {item["cell"]} · {label}</b>'
                        f'<div>{escape(item["message"])}</div></div>')
        score = self["score"]
        return ('<section style="background:#fff;color:#182128;padding:18px;border:1px solid #aab5bb;'
                'border-radius:10px;max-width:720px;font:15px/1.5 system-ui,sans-serif">'
                f'<strong style="font-size:22px">Notebook health · {score}/100</strong><br>'
                f'<progress aria-label="Notebook health" max="100" value="{score}"></progress>'
                + ("".join(rows) or "<p>PASS · No issues detected by static checks.</p>") + '</section>')
