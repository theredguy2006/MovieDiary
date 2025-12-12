# fix_env_bom.py — reads .env with utf-8-sig to strip BOM, rewrites as utf-8 (no BOM)
from pathlib import Path

p = Path('./.env').resolve()
if not p.exists():
    raise SystemExit(".env not found at: " + str(p))

# read using utf-8-sig which will drop BOM if present
text = p.read_text(encoding='utf-8-sig')

# Optional sanity: remove any leading BOM characters still present in the name line
# (this handles weird cases where BOM could have ended up in the key name)
lines = []
for line in text.splitlines():
    # strip BOM from start of line if somehow survived
    if line.startswith('\ufeff'):
        line = line.lstrip('\ufeff')
    lines.append(line)
clean = "\n".join(lines) + ("\n" if text.endswith("\n") else "")

# write back as clean UTF-8 (no BOM)
p.write_text(clean, encoding='utf-8')
print("Fixed .env: removed BOM (if present) and rewrote as UTF-8.")
