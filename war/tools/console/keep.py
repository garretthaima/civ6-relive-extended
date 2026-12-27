"""Keeps the one connection to the game's console. Commands come from civ2.py over port 14318 on this PC only."""
import socket, json, sys, time
sys.path.insert(0, sys.argv[1]); import civ
srv = socket.create_server(('127.0.0.1', 14318)); game = None
while True:
    c, _ = srv.accept()
    try:
        q = json.loads(c.makefile().readline())
        if q.get('stop'): c.sendall(b'bye'); c.close(); break
        if game is None:
            game = socket.create_connection(('127.0.0.1', 4318), 5); civ.send(game, 4, 'APP:'); 
        game.settimeout(q.get('wait', 20))
        st = civ.states(game)
        if q['state'] == '--states': out = json.dumps(st)
        elif q['state'] not in st: out = 'no such state now: ' + q['state']
        else: out = '\n'.join(civ.run(game, st[q['state']], q['code'], q.get('wait', 20)))
    except (TimeoutError, socket.timeout): out = 'busy'
    except OSError as e: out = 'lost: %r' % e; game = None
    except EOFError as e: out = 'lost: %r' % e; game = None
    try: c.sendall(out.encode('utf-8', 'replace')); c.close()
    except OSError: pass
