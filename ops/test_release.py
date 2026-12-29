from release import *
import functools, http.server, shutil, threading, urllib.request

payload = Path(sys.argv[1]).read_bytes()
digest = hashlib.sha256(payload).hexdigest()
with TemporaryDirectory() as directory:
    root = Path(directory)
    old = 'releases/'+'0'*40
    live = root/'staging'
    shutil.copytree('public',root/old)
    with (root/old/'robots.txt').open('ab') as f:
        f.write(b'\n# staging only\n')
    shutil.copytree(root/old,live)
    switch(root,old)
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=str(live)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    def check(folder,sha):
        for n in FILES:
            with urllib.request.urlopen('http://127.0.0.1:%d/'%server.server_port+n.removesuffix('index.html'),timeout=5) as r:
                assert r.read()==(root/'releases'/sha/n).read_bytes(),n
    def failure(folder,sha):
        check(folder,sha)
        raise RuntimeError('simulated probe failure')
    try:
        deploy(root,'1'*40,digest,payload,failure,live)
    except RuntimeError:
        assert os.readlink(root/'current') == old
        check(live,'0'*40)
    else:
        raise AssertionError('rollback did not run')
    deploy(root,'2'*40,digest,payload,check,live)
    switch(root,old,live)
    check(live,'0'*40)
    server.shutdown()
    server.server_close()
    print('Staging passed, including automatic and manual rollback')
