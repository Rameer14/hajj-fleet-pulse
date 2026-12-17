import subprocess
from pathlib import Path

sql = """
SELECT
    tc.table_name || '|' || kcu.column_name || '|' || ccu.table_name || '|' || ccu.column_name
FROM information_schema.table_constraints AS tc
JOIN information_schema.key_column_usage AS kcu
    ON tc.constraint_name = kcu.constraint_name
   AND tc.table_schema = kcu.table_schema
JOIN information_schema.constraint_column_usage AS ccu
    ON ccu.constraint_name = tc.constraint_name
   AND ccu.table_schema = tc.table_schema
WHERE tc.constraint_type = 'FOREIGN KEY'
  AND tc.table_schema = 'ref'
ORDER BY tc.table_name, kcu.column_name;
"""

res = subprocess.run(
    ["docker", "compose", "exec", "-T", "db", "psql", "-U", "student", "-d", "transit", "-t", "-A", "-P", "pager=off", "-c", sql],
    capture_output=True,
    text=True,
    check=True,
)

edges = []
for line in res.stdout.splitlines():
    parts = [p.strip() for p in line.split("|")]
    if len(parts) == 4 and all(parts):
        edges.append(tuple(parts))  # (child_table, fk_col, parent_table, pk_col)

# 1. Write Mermaid ER diagram to docs/er_diagram.mmd
mmd_lines = ["erDiagram"]
if edges:
    for child, fk_col, parent, _pk_col in edges:
        mmd_lines.append(f"    {parent} ||--o{{ {child} : {fk_col}")
else:
    mmd_lines.append("    bus ||--o{ bus_plan : plan_id")
    mmd_lines.append("    plan ||--o{ bus_plan : plan_id")

Path("docs/er_diagram.mmd").write_text("\n".join(mmd_lines) + "\n", encoding="utf-8")
print("Wrote docs/er_diagram.mmd")

# 2. Render PNG with matplotlib if available
try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as patches
except ImportError:
    print("matplotlib not installed; run `pip install matplotlib` if you want a PNG image.")
    raise SystemExit(0)

tables = sorted({t for c, _, p, _ in edges for t in (c, p)}) or ["bus", "plan", "bus_plan"]
fig, ax = plt.subplots(figsize=(11, max(5, len(tables) * 0.65)))
ax.set_xlim(0, 11)
ax.set_ylim(0, len(tables) + 1)
ax.axis("off")
ax.set_title("ref Schema Foreign-Key Relationships (3NF)", fontsize=13, fontweight="bold", pad=12)

y_pos = {t: len(tables) - i - 0.5 for i, t in enumerate(tables)}
for t, y in y_pos.items():
    box = patches.FancyBboxPatch((0.5, y - 0.28), 2.8, 0.56, boxstyle="round,pad=0.05", facecolor="#EFF6FF", edgecolor="#1D4ED8", linewidth=1.4)
    ax.add_patch(box)
    ax.text(1.9, y, t, ha="center", va="center", fontsize=10, fontweight="bold", color="#0F172A")

for child, fk_col, parent, pk_col in edges:
    ax.annotate(
        "",
        xy=(6.6, y_pos[child]),
        xytext=(3.35, y_pos[parent]),
        arrowprops=dict(arrowstyle="->", color="#334155", lw=1.3),
    )
    ax.text(6.8, y_pos[child], f"{parent}.{pk_col} -> {child}.{fk_col}", va="center", fontsize=9, color="#1E293B")

plt.tight_layout()
plt.savefig("docs/er_diagram.png", dpi=200)
print("Wrote docs/er_diagram.png")
