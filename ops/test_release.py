from release import *

payload = Path(sys.argv[1]).read_bytes()
digest = hashlib.sha256(payload).hexdigest()
with TemporaryDirectory() as directory:
    root = Path(directory)
    old = 'releases/'+'0'*40
    (root/old).mkdir(parents=True)
    switch(root,old)
    def failure(*args):
        raise RuntimeError('simulated HTTPS failure')
    try:
        deploy(root,'1'*40,digest,payload,failure)
    except RuntimeError:
        assert os.readlink(root/'current') == old
    else:
        raise AssertionError('expected failed check')
    deploy(root,'2'*40,digest,payload,lambda *_: None)
    for name in FILES:
        assert (root/'current'/name).read_bytes() == (Path('public')/name).read_bytes()
    switch(root,old)
    assert os.readlink(root/'current') == old
    print('Dry run passed')
