"""python civ.py <state name> <lua | @file>   or   python civ.py --states : talks to the console of a running Civ 6 on this PC."""
import socket, struct, sys, time
def send(s, tag, text): b = text.encode() + b'\0'; s.sendall(struct.pack('<Ii', len(b), tag) + b)
def exact(s, n):
    b = b''
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c: raise EOFError('the game closed the connection')
        b += c
    return b
def recv(s): n, tag = struct.unpack('<Ii', exact(s, 8)); return tag, exact(s, n)
def connect():
    s = socket.create_connection(('127.0.0.1', 4318), 5); s.settimeout(20); send(s, 4, 'APP:'); recv(s); return s
def states(s):
    send(s, 4, 'LSQ:')
    while True:
        tag, b = recv(s)
        if tag == 4:
            p = [x.decode(errors='replace') for x in b.split(b'\0')]
            return {p[i + 1]: int(p[i]) for i in range(0, len(p) - 1, 2) if p[i].isdigit()}
def run(s, index, code, wait=20):
    mark = 'DONE%d' % time.time_ns()
    # everything on one line numbering; errors are caught so that the end mark always comes
    send(s, 3, 'CMD:%d:local ok,e=pcall(function() %s\nend) if not ok then print("LUA ERROR "..tostring(e)) end print("%s")' % (index, code, mark))
    out, end = [], time.time() + wait
    while time.time() < end:
        tag, b = recv(s); t = b.replace(b'\0', b' ').decode(errors='replace').strip()
        if mark in t and 'CMD' not in t: return out
        if tag == -1 or 'ERR' in t[:5]: out.append(t)
        if t.startswith('ERR'): return out
    return out + ['(no end mark)']
if __name__ == '__main__':
    s = connect(); st = states(s)
    if sys.argv[1] == '--states': print(len(st), st)
    else:
        code = open(sys.argv[2][1:], encoding='utf-8').read() if sys.argv[2].startswith('@') else sys.argv[2]
        if sys.argv[1] not in st: print('no such state now:', sys.argv[1], '| known:', len(st)); sys.exit(1)
        print('\n'.join(run(s, st[sys.argv[1]], code)))
