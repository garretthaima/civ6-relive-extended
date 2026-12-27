import socket, json, sys
code = sys.argv[2] if len(sys.argv) > 2 else ''
if code.startswith('@'): code = open(code[1:], encoding='utf-8').read()
s = socket.create_connection(('127.0.0.1', 14318), 5); s.settimeout(90)
s.sendall((json.dumps({'stop': 1} if sys.argv[1] == '--stop' else {'state': sys.argv[1], 'code': code}) + '\n').encode()); out = b''
while True:
    d = s.recv(65536)
    if not d: break
    out += d
sys.stdout.reconfigure(encoding='utf-8'); print(out.decode())
