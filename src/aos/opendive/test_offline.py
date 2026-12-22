#!/usr/bin/python3
"""Run as ordinary user in a private X11 session with no provider keys."""
from pathlib import Path
import os
import subprocess as sp
import tempfile
import time
PLUGIN = """from pathlib import Path
import globalPluginHandler
from speech.extensions import pre_speech
class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        pre_speech.register(self.capture)
        Path.home().joinpath('speech').touch()
    def capture(self, speechSequence):
        with Path.home().joinpath('speech').open('a') as stream:
            print(' '.join(item for item in speechSequence if isinstance(item,str)),file=stream)
"""

def wait_for(check, timeout=8):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(.2)
    raise AssertionError(check.__name__)





def exercise(home):
    processes = []
    speech = home / 'speech'
    turkish = os.environ['LANG'].startswith('tr')
    category = 'Yapay Zeka' if turkish else 'Artificial Intelligence'

    def launch(*args):
        processes.append(sp.Popen(args, stdout=sp.DEVNULL))

    def key(name):
        start = speech.stat().st_size
        sp.run(['xdotool', 'key', name], check=True)
        time.sleep(.35)
        msg = speech.read_bytes()[start:].decode(errors='replace').strip()
        print(name, repr(msg[-180:]), flush=True)
        return msg

    try:
        launch('pulseaudio', '--daemonize=no', '--exit-idle-time=-1', '-n',
               '-L', 'module-native-protocol-unix', '-L', 'module-null-sink')
        launch('marco', '--no-composite')
        launch('/usr/libexec/mate-settings-daemon')
        time.sleep(1)
        launch('/usr/bin/accessimind-reader', '--minimal')
        wait_for(speech.exists, 20)
        cfg=home/'.config/opendive'
        cfg.mkdir(exist_ok=True)
        (cfg/'settings.json').write_text('{"firstRunCompleted":true,"offlineDemo":true,"alwaysListen":false,"liveProvider":"none"}')
        if os.getenv('DIVE_STATUS_TEST'):
            import json, threading
            from http.server import BaseHTTPRequestHandler, HTTPServer
            class Handler(BaseHTTPRequestHandler):
                def do_POST(self):
                    body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                    call=dict(index=0, type='function', function=dict(name='computer_action', arguments='{broken'))
                    event=dict(choices=[dict(index=0,delta=dict(tool_calls=[call]))])
                    if os.getenv('DIVE_STATUS_TEST')=='success':
                        assert body['response_format']['type']=='json_schema' and 'tools' not in body
                        action={'action':'type','text':'HelloDive','finish_on_success':True,'summary':'Örnek metin yazıldı.'}
                        event=dict(choices=[dict(index=0,delta=dict(content=json.dumps(action)))])
                    self.send_response(200)
                    self.send_header('Content-Type','text/event-stream')
                    self.end_headers()
                    self.wfile.write(('data: '+json.dumps(event)+'\n\ndata: [DONE]\n\n').encode())
            server=HTTPServer(('127.0.0.1',0),Handler)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            data=dict(firstRunCompleted=True,offlineDemo=False,alwaysListen=False,liveProvider='none',
                      actorProvider='ollama',actorBaseURL=f'http://127.0.0.1:{server.server_port}/v1',actorModel='gemma4:e2b')
            (cfg/'settings.json').write_text(json.dumps(data))
        launch('/usr/bin/accessimind-opendive')
        time.sleep(4)
        if os.getenv('DIVE_STATUS_TEST') != 'tools':
            launch('pluma')
            time.sleep(2)
            # Establish the editor as the intended target even under focus-stealing prevention.
            sp.run(['xdotool','search','--onlyvisible','--class','pluma','windowactivate','--sync'],check=True,timeout=4)
            time.sleep(.5)
            assert 'Pluma' in sp.getoutput('xdotool getwindowfocus getwindowname')
        key('ctrl+shift+space')
        time.sleep(.9)
        if os.getenv('DIVE_STATUS_TEST') == 'tools':
            # Use the Reader's report-focus command independently of typed echo.
            key('F7')
            assert 'Araç ara' in key('Insert+Tab')
            key('F7')
            assert 'Görev' in key('Insert+Tab')
            key('F7')
            assert 'Araç ara' in key('Insert+Tab')
            sp.run(['xdotool', 'type', '--delay', '40', 'kontrol merkez'], check=True)
            time.sleep(.5)
            selection = key('Tab') + key('Insert+Tab')
            assert 'Kontrol Merkezi' in selection, selection
            def center_visible():
                return sp.run(['xdotool', 'search', '--onlyvisible', '--name', 'Kontrol Merkezi'],
                              stdout=sp.DEVNULL, timeout=3).returncode == 0
            assert not center_visible()
            key('Return')
            wait_for(center_visible)
            print('Kontrol Merkezi opened with one Return', flush=True)
            return
        if os.getenv('DIVE_STATUS_TEST')=='desktop':
            def submit(text):
                key('ctrl+a')
                sp.run(['xdotool','type','--delay','20',text],check=True)
                key('Return')
                time.sleep(1.6)
            submit('list settings')
            key('F8')
            key('ctrl+shift+c')
            assert 'org.mate.interface' in sp.check_output(['xclip','-selection','clipboard','-o'],timeout=4).decode()
            key('F6')
            submit('list windows')
            key('F8')
            key('ctrl+shift+c')
            result=sp.check_output(['xclip','-selection','clipboard','-o'],timeout=4).decode()
            print('Window discovery',result[:180],flush=True)
            assert 'Pluma' in result
            key('F6')
            submit('open settings')
            names=sp.getoutput('xdotool search --onlyvisible --name . getwindowname %@')
            print('Windows',names[:300],flush=True)
            assert 'Merkezi' in names or 'Control Center' in names
            return
        if os.getenv('DIVE_SETTINGS_TEST'):
            key('Return')
            time.sleep(.5)
            assert 'Enter a task' in speech.read_text()
            assert 'Settings' in key('Tab')
            key('Return')
            time.sleep(2)
            key('Insert+Tab')
            for _ in range(5):
                if 'radio button' in key('Tab'): break
            else: raise AssertionError('Provider not reachable from keyboard')
            assert 'OpenAI Realtime' in key('Right')
            key('Tab')
            assert 'protected' in key('Insert+Tab')
            sp.run(['xdotool','type','--delay','40','fixtureonly'],check=True)
            key('ctrl+s')
            time.sleep(.9)
            import json
            saved=json.loads((cfg/'settings.json').read_text())
            assert saved['liveProvider']=='openai' and saved['actorProvider']=='none'
            assert not saved['alwaysListen'] and 'fixtureonly' not in str(saved)
            print('OpenAI preset applied, microphone off',flush=True)
            key('Escape')
            time.sleep(1)
            key('ctrl+shift+space')
            assert 'Task' in key('Insert+Tab')
            return
        key('Insert+Tab')
        sp.run(['xdotool','type','--delay','30','sample task' if os.getenv('DIVE_STATUS_TEST') else 'type HelloDive'],check=True)
        key('Return')
        time.sleep(2)
        print('WINDOW',sp.getoutput('xdotool getwindowfocus getwindowname'),speech.read_text()[-350:],flush=True)
        assert 'OpenDive' in sp.getoutput('xdotool getwindowfocus getwindowname')
        assert ('İzin ver' if turkish else 'Allow') in key('Tab')
        key('Return')
        time.sleep(4)
        print(speech.read_text()[-440:],flush=True)
        if os.getenv('DIVE_STATUS_TEST')=='1':
            assert 'Modelin komutu okunamadı' in speech.read_text()
            key('F8')
            assert 'Adım sayısı 0' in key('Insert+Tab')
            key('F6')
            assert 'Görev' in key('Insert+Tab')
            return
        sp.run(['xdotool','search','--onlyvisible','--class','pluma','windowactivate','--sync'],timeout=4)
        key('ctrl+a')
        key('ctrl+c')
        copied=sp.run(['xclip','-selection','clipboard','-o'],capture_output=True,text=True,timeout=4).stdout
        print('copied',repr(copied),flush=True)
        assert copied.strip()=='HelloDive'
        if os.getenv('DIVE_STATUS_TEST')=='success':
            key('ctrl+shift+space')
            time.sleep(.5)
            key('F8')
            assert 'Örnek metin yazıldı' in key('Insert+Tab')
            key('ctrl+shift+c')
            time.sleep(.7)
            result=sp.check_output(['xclip','-selection','clipboard','-o'],timeout=4).decode()
            assert 'Örnek metin yazıldı' in result and 'sample task' not in result
            print('Verified X11 clipboard result',flush=True)
            print(speech.read_text()[-230:],flush=True)
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except sp.TimeoutExpired:
                    p.kill()
                    p.wait()


def main(lang):
    if os.geteuid()==0: raise SystemExit('Use a standard user')
    print(lang,flush=True)
    with tempfile.TemporaryDirectory(prefix='ai-menu-') as tmp:
        home=Path(tmp)
        cfg=home/'.config/linda'
        plugins=cfg/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        (plugins/'speechCheck.py').write_text(PLUGIN)
        ini=Path('/etc/skel/.config/linda/nvda.ini').read_text().replace('showWelcomeDialogAtStartup = True','showWelcomeDialogAtStartup = False')
        if lang.startswith('en'):
            ini=ini.replace('language = tr','language = en').replace('voice = tr','voice = en-us')
        (cfg/'nvda.ini').write_text(ini+'\n[development]\nenableScratchpadDir = True\n')
        (home/'Desktop').mkdir()
        env=dict(HOME=tmp,XDG_RUNTIME_DIR=tmp,LANG=lang,ACCESSIBILITY_ENABLED='1',XDG_CURRENT_DESKTOP='MATE',DESKTOP_SESSION='mate',NO_AT_BRIDGE='0',PATH='/usr/local/bin:/usr/bin:/bin',PULSE_SERVER='unix:'+tmp+'/pulse/native',AI_MENU_PRIVATE_TEST=tmp,DIVE_STATUS_TEST=os.getenv('DIVE_STATUS_TEST',''),DIVE_SETTINGS_TEST=os.getenv('DIVE_SETTINGS_TEST',''))
        result=sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],cwd=home,env=env,stderr=sp.PIPE)
        if result.returncode: print(result.stderr.decode(errors='replace')[-2600:])
        return result.returncode


if __name__=='__main__':
    if os.getenv('AI_MENU_PRIVATE_TEST')==os.getcwd() and Path.cwd().name.startswith('ai-menu-'):
        exercise(Path.cwd())
    else:
        if os.getenv('DIVE_STATUS_TEST'): raise SystemExit(main('tr_TR.UTF-8'))
        raise SystemExit(any([main(locale) for locale in ('en_US.UTF-8',)]))

