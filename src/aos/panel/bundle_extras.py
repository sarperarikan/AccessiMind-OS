from pathlib import Path
import base64
import zipfile

def prepare(src, tree):
    files = {
        "enhancedObjectNavigation": ("manifest.ini", "copying.txt", "linux-port.txt", "globalPlugins/enhancedObjectNavigation.py"),
        "accessimind_ibm": ("manifest.ini", "synthDrivers/amIbm.py")
    }
    content = {}
    for name, paths in files.items():
        content[name] = {}
        with zipfile.ZipFile(tree/(name+'.nvda-addon'), 'w', zipfile.ZIP_DEFLATED) as archive:
            for path in paths:
                data = (src/'ports'/name/path).read_bytes()
                content[name][path] = base64.b64encode(data).decode('ascii')
                archive.writestr(path, data)
    template = (src/'aos/panel/install_extras.py').read_text(encoding='utf8')
    (tree/'reader-extras.py').write_text(template.replace('FILES = {}','FILES = '+repr(content)), encoding='utf8')
