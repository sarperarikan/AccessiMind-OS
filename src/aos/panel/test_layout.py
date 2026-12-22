"""Verify the exact panel layout procedure on an isolated X server."""
from pathlib import Path
import subprocess as sp
script = Path(__file__).with_name('Desktop.cs').read_text(encoding='utf-8').split('ApplyLayout = @"')[1].split('";')[0]
probe = '''
import subprocess as sp,sys
script=sys.stdin.read()
for sel in ['tr:f','tr','us','tr:f','us']:
    sp.run(['python3','-I','-c',script,sel],check=True)
    keys = sp.check_output(['xmodmap','-pke'],text=True).splitlines()
    mapping = {int(row.split()[1]):row.split()[3] for row in keys if len(row.split())>=4}
    print(sel,mapping[24],mapping[34])
    assert (mapping[24],mapping[34])=={'tr:f':('f','q'),'tr':('q','gbreve'),'us':('q','bracketleft')}[sel]
'''
sp.run(['wsl','-d','AccessiMind-OS','-u','reader','--cd','/','-e','xvfb-run','-a','-s','-noreset','python3','-c',probe],input=script.encode(),check=True)