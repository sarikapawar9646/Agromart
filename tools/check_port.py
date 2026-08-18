import socket
import sys
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    s.bind(('127.0.0.1', 5000))
    s.close()
    print('PORT_OK')
    sys.exit(0)
except Exception as e:
    print('PORT_ERR', e)
    sys.exit(2)
