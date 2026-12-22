"""Use for a short local integration test with the installed Windows model."""
import os, subprocess as sp, time
from pathlib import Path
base=['wsl','-d','AccessiMind-OS','-u','reader','--cd','/','-e','python3','-I','-']
probe="""import socket
s=socket.socket()
print(s.connect_ex(('127.0.0.1',11434)))
"""
def free():
 return sp.check_output(base,input=probe.encode()).strip()==b'111'
assert free()
script="""import http.client,json,time
def request(url,data=None):
 c=http.client.HTTPConnection('127.0.0.1',11434,timeout=60)
 c.request('POST' if data else 'GET',url,json.dumps(data) if data else None,{'Content-Type':'application/json'})
 r=c.getresponse()
 body=r.read()
 print(url,r.status,len(body),flush=True)
 return r.status,body
status,body=request('/api/tags')
assert status==200
ids=[m['name'] for m in json.loads(body)['models']]
assert ids and not any('cloud' in i for i in ids)
assert 'gemini-3-pro-preview:latest' not in ids
assert request('/v1/models')[0]==200
assert request('/api/pull',{'model':'fake'})[0]==404
assert request('/v1/chat/completions',{'model':'gemini-3-pro-preview:latest'})[0]==403
assert request('/v1/chat/completions',{'model':'unknown'})[0]==403
if 'gemma3:1b' in ids:
 for stream in (False,True):
  status,body=request('/v1/chat/completions',{'model':'gemma3:1b','messages':[{'role':'user','content':'Reply OK'}],'stream':stream,'max_tokens':4})
  assert status==200
  assert b'[DONE]' in body if stream else json.loads(body)['choices']
"""
p=sp.Popen([str(Path('OllamaBridge.exe').resolve()),'reader',str(os.getpid())])
try:
 time.sleep(1.5)
 assert p.poll() is None
 sp.run(base,input=script.encode(),check=True)
finally:
 if p.poll() is None:p.terminate()
 p.wait()
 time.sleep(1)
 assert free()
