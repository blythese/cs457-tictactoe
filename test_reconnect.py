import unittest, socket, subprocess, sys, time, json
from server import make_message, encode_message
class Recovery(unittest.TestCase):
 def test_resume(self):
  with socket.socket() as probe:
   probe.bind(('127.0.0.1',0)); port=probe.getsockname()[1]
  proc=subprocess.Popen([sys.executable,'server.py','-p',str(port)],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  sockets=[]
  def join(alias):
   s=socket.create_connection(('127.0.0.1',port),timeout=3); sockets.append(s); f=s.makefile('rb'); send(s,'CONNECT',alias,{'player_alias':alias}); return s,f
  def send(s,k,a,p): s.sendall(encode_message(make_message(k,a,p)))
  def get(f,k):
   while True:
    line=f.readline(); self.assertTrue(line); m=json.loads(line)
    if m['msg_type']==k:return m['payload']
  try:
   time.sleep(.3); a,af=join('Alice'); get(af,'LOBBY_WAIT'); b,bf=join('Bob'); get(af,'GAME_START'); get(bf,'GAME_START')
   send(a,'MOVE','Alice',{'row':0,'col':0}); before=get(bf,'STATE_UPDATE'); get(af,'STATE_UPDATE')
   a.shutdown(socket.SHUT_RDWR); af.close(); a.close(); self.assertTrue(get(bf,'STATE_UPDATE')['paused'])
   a2,af2=join('Alice'); after=get(af2,'STATE_RESUME'); get(bf,'STATE_RESUME')
   for k in ('board','active_player','score_player_1','score_player_2'): self.assertEqual(before[k],after[k])
   self.assertFalse(after['paused']); send(b,'MOVE','Bob',{'row':1,'col':1}); self.assertEqual(get(af2,'STATE_UPDATE')['board'][4],'O')
   af2.close(); bf.close()
  finally:
   for s in sockets:s.close()
   proc.terminate(); proc.wait(timeout=5)
if __name__=='__main__':unittest.main()
