import sys,time; sys.path.insert(0,sys.argv[1]); import civ
team=sys.argv[2]=='team'; t=time.time(); s=None
while time.time()-t<80:
    try:
        if s is None: s=civ.connect()
        st=civ.states(s)
        if 'MainMenu' in st: break
    except (OSError,EOFError): s=None
    time.sleep(2)
else: print('no menu'); sys.exit(1)
time.sleep(2); i=st['MainMenu']; rd=lambda f: open(sys.argv[1]+'/'+f,encoding='utf-8').read()
print(civ.run(s,i,rd('load.lua'))); time.sleep(6)
for k in ('CRISIS','HOME','AMBITION','REVENGE'): civ.run(s,i,'GameConfiguration.SetValue("RWAR_%s",true)' % k)      # an old saved setup doesn't have them; the setup screen fills them in, this shortcut skips it
if team: print(civ.run(s,i,'GameConfiguration.SetToPreGame() PlayerConfigurations[1]:SetTeam(0) PlayerConfigurations[0]:SetTeam(0) print("teams",PlayerConfigurations[0]:GetTeam(),PlayerConfigurations[1]:GetTeam())'))
import struct; b=('CMD:%d:%s'%(i,rd('host.lua'))).encode()+b'\0'; s.sendall(struct.pack('<Ii',len(b),3)+b); time.sleep(1); s.close(); print('hosting')
