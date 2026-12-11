from app.api.v1.tickets import router

for r in router.routes:
    print(r.path, sorted(r.methods))
