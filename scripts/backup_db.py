import os
import shutil
import datetime

src = 'agromart.db'
if not os.path.exists(src):
    print('Database file not found:', src)
    raise SystemExit(1)

ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
dst = f'agromart.db.bak_{ts}'
shutil.copy(src, dst)
print('Backup created:', dst)
