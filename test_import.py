import importlib, traceback

try:
    importlib.invalidate_caches()
    import agromart.main as m
    print('imported', m)
    print('main_bp' in dir(m))
except Exception:
    traceback.print_exc()
