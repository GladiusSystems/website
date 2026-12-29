"""Install separately as root-owned forced command on Linux. No shell access."""
import hashlib, io, os, re, subprocess, sys, zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).with_name('releases-root').resolve(strict=True) if __name__ == '__main__' else None
FILES = {'index.html', 'project/ru/index.html', 'opensource.css', 'heading.svg',
         'favicon-gladius-5ac5cb76.svg', 'favicon.ico', 'favicon.svg'}

def switch(root, target):
    if not re.fullmatch(r'releases/[0-9a-f]{40}', target) or not (root/target).is_dir():
        raise ValueError('unknown release')
    tmp = root/'.next'
    tmp.symlink_to(target, target_is_directory=True)
    os.replace(tmp, root/'current')

def test_https(folder, sha):
    for name in sorted(FILES):
        path = name.removesuffix('index.html')
        data = subprocess.check_output(['curl','-fsS','--max-time','15',
            'https://gladius.systems/'+path+'?release='+sha])
        if path.endswith('/') or not path:
            def normalize(b):
                b = re.sub(rb'<script data-cfasync="false" src="/cdn-cgi/scripts/[^"]+/cloudflare-static/email-decode.min.js"></script>', b'', b)
                b = re.sub(rb'<span class="__cf_email__" data-cfemail="[a-f0-9]+">.*?</span>',b'CONTACT',b)
                b = re.sub(rb'(mailto:|/cdn-cgi/l/email-protection#)[^"]+', b'MAIL', b)
                return b.replace(b'contact@gladius.systems', b'CONTACT')
            if normalize(data) != normalize((folder/name).read_bytes()):
                raise ValueError('HTTPS mismatch: '+name)
        elif data != (folder/name).read_bytes():
            raise ValueError('HTTPS mismatch: '+name)

def deploy(root, sha, digest, payload, probe=test_https):
    if not re.fullmatch('[a-f0-9]{40}',sha) or hashlib.sha256(payload).hexdigest()!=digest:
        raise ValueError('invalid release')
    previous = os.readlink(root/'current')
    if not re.fullmatch('releases/[a-f0-9]{40}',previous) or not (root/previous).is_dir():
        raise ValueError('baseline missing')
    target = 'releases/'+sha
    folder = root/target
    with zipfile.ZipFile(io.BytesIO(payload)) as z, TemporaryDirectory(dir=root) as stage:
        if set(z.namelist()) != FILES or len(z.namelist())!=len(FILES):
            raise ValueError('unexpected entries')
        for name in FILES:
            if not 0 < z.getinfo(name).file_size < 500000:
                raise ValueError(name)
            dest = Path(stage)/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(name))
        os.chmod(stage,0o755)
        if folder.exists():
            if any((folder/n).read_bytes()!=(Path(stage)/n).read_bytes() for n in FILES):
                raise ValueError('immutable release')
        else:
            os.rename(stage,folder)
    print('previous',previous,flush=True)
    switch(root,target)
    try:
        probe(folder,sha)
    except BaseException:
        switch(root,previous)
        print('rolled back',previous,flush=True)
        raise

if __name__ == '__main__':
    import fcntl
    with (ROOT/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        cmd = os.environ.get('SSH_ORIGINAL_COMMAND','').split()
        if len(cmd)==3 and cmd[0]=='publish':
            deploy(ROOT,cmd[1],cmd[2],sys.stdin.buffer.read(4000001))
        elif len(cmd)==2 and cmd[0]=='rollback' and re.fullmatch('[0-9a-f]{40}',cmd[1]):
            switch(ROOT,'releases/'+cmd[1])
            test_https(ROOT/'current',cmd[1])
        else:
            sys.exit('unsupported command')
