import sqlite3
con = sqlite3.connect('instance/inventory.sqlite3')
print('users:', con.execute('SELECT COUNT(*) FROM user').fetchone()[0])
print('bookings:', con.execute('SELECT COUNT(*) FROM booking').fetchone()[0])
print('treks:', con.execute('SELECT COUNT(*) FROM trek').fetchone()[0])
print('details:', con.execute('SELECT COUNT(*) FROM details').fetchone()[0])
