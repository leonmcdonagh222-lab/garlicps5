"""Second pass: remove remaining worker locks and warnings from Josiah Saves pages."""
import re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]

def sub(rel, pattern, repl, flags=re.S):
    p = ROOT / rel
    t = p.read_text(encoding="utf-8")
    t2, n = re.subn(pattern, repl, t, count=1, flags=flags)
    if n:
        p.write_text(t2, encoding="utf-8")
    print(rel, n)

sub("templates/base.html", r"\{% if ps5_workers > 0 %\}(.*?)\{% else %\}.*?\{% endif %\}", r"\1")
sub("templates/base.html", r"\s*<div class=\"nav-workers\">.*?</div>\s*", "\n")
sub("templates/dashboard.html", r"\{% if ps5_workers > 0 %\}(.*?)\{% else %\}.*?\{% endif %\}", r"\1")
p = ROOT / "templates/dashboard.html"
t = p.read_text(encoding="utf-8")
t = t.replace("Add the PSN Account ID that owns the save. The worker signs output for this account.", "Add the PSN Account ID that owns the save.")
p.write_text(t, encoding="utf-8")
sub("templates/createsave.html", r"\{% if ps5_workers_online %\}(\s*<label.*?</label>\s*)\{% endif %\}", r"\1")
p = ROOT / "templates/landing.html"
t = p.read_text(encoding="utf-8")
t = re.sub(r"\s*\{% if ps5_workers > 0 %\}\s*<p class=\"js-status-note\">.*?</p>\s*(?:<div class=\"js-status-cmd\">.*?</div>\s*)?\{% endif %\}", "", t, count=1, flags=re.S)
t = t.replace('<div class="js-stat"><strong>{{ ps5_workers }}</strong><span>PS5 workers online</span></div>', '')
t = t.replace('<span class="tag">Needs PS5 worker</span>', '<span class="tag">PS5 save file</span>')
p.write_text(t, encoding="utf-8")
print("NO_WORKER_UI2_DONE")
