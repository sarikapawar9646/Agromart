import sqlite3

conn = sqlite3.connect('agromart.db')
cur = conn.cursor()
print('PRAGMA table_info(ratings):')
for row in cur.execute("PRAGMA table_info('ratings')"):
    print(row)
print('\nCREATE TABLE schema for ratings:')
print(cur.execute("SELECT sql FROM sqlite_master WHERE tbl_name='ratings' AND type='table'").fetchone())
print('\nIndexes:')
for row in cur.execute("PRAGMA index_list('ratings')"):
    print(row)
conn.close()