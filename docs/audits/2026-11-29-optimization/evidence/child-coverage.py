import subprocess,sys
for script in ['tools/check_comments.py','tools/check_app_tests.py']:
    p=subprocess.run([sys.executable,script]);assert p.returncode==0
