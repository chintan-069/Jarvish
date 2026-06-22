import os
import subprocess
path = r'C:\Program Files (x86)\Microsoft Office\root\Office16\WINWORD.EXE'
print('path=', path)
print('exists=', os.path.exists(path))
if os.path.exists(path):
    try:
        subprocess.Popen([path], start_new_session=True)
        print('started=True')
    except Exception as e:
        print('started=False', e)
else:
    print('started=False: path missing')
