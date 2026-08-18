from agromart import create_app
app = create_app()
for r in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
    methods = ','.join(sorted(r.methods))
    print(f"{r.rule:30} {methods:30} -> {r.endpoint}")
