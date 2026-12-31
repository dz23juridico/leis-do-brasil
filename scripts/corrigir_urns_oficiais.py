import csv
from pathlib import Path

path = Path("dados/essenciais.csv")
with path.open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))
for row in rows:
    row["urn"] = row["urn"].replace(":decreto-lei:", ":decreto.lei:").replace(":lei-complementar:", ":lei.complementar:")
with path.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(f"URN_CORRIGIDAS={sum(('decreto.lei' in row['urn'] or 'lei.complementar' in row['urn']) for row in rows)}")
