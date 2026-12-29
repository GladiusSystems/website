from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
import hashlib, re, subprocess, sys, zipfile
import html5lib, tinycss2

pages = {'blog/idea/index.html': 'ru', 'index.html': 'en', 'project/ru/index.html': 'ru'}
allowed = set(pages) | {'site.css', 'project.css', 'paper.css', 'sitemap.xml', 'robots.txt', 'lettering.svg', 'favicon.ico', 'favicon.svg', 'favicon-gladius-5ac5cb76.svg',
                        'heading.svg', 'opensource.css'}
base = 'https://gladius.systems/'
def require(ok, issue):
    if not ok:
        raise ValueError(issue)

def rules(tokens, name):
    for t in tokens:
        require(t.type != 'error', (name, t.source_line))
        if t.type == 'qualified-rule' or (t.type == 'at-rule' and t.content is not None):
            rules(tinycss2.parse_blocks_contents(t.content), name)
        if t.type == 'declaration':
            require(t.value and all(v.type != 'error' for v in t.value), name)

def check(files):
    require(set(files) == allowed, set(files) ^ allowed)
    links, ids = [], {}
    for name, raw in files.items():
        require(0 < len(raw) < 500000, name)
        if name.endswith('.ico'):
            require(raw.startswith(b'\0\0\1\0'), name)
            continue
        s = raw.decode('utf8')
        require(not re.search(r'(?i)PRIVATE KEY|github_pat_|gh[pousr]_|AKIA[A-Z0-9]{16}|(?:token|password|secret)\s*[:=]', s), name)
        if name.endswith('.css'):
            rules(tinycss2.parse_stylesheet(s), name)
            require(not re.search(r'(?i)@import|url\s*\(', s), 'Review new CSS dependencies')
        if name.endswith('.js'):
            subprocess.run(['node','--check'], input=raw, check=True)
        if name not in pages:
            continue
        doc = html5lib.HTMLParser(strict=True, namespaceHTMLElements=False).parse(s)
        require(doc.get('lang') == pages[name] and doc.findtext('head/title'), name)
        require(name == 'blog/idea/index.html' or {e.get('hreflang'): e.get('href') for e in doc.iter('link') if e.get('hreflang')}
                == {'en':base,'ru':base+'project/ru/','x-default':base}, name)
        ids[name] = set()
        for e in doc.iter():
            if e.get('id'):
                require(e.get('id') not in ids[name], name)
                ids[name].add(e.get('id'))
            if e.tag == 'script' and e.text:
                subprocess.run(['node','--check'], input=e.text.encode(), check=True)
            for key in ['src','href']:
                if key in e.attrib:
                    url = urlsplit(urljoin(base+name, e.get(key)))
                    require(url.scheme in ['https','mailto'], name)
                    if url.netloc == 'gladius.systems':
                        links.append((unquote(url.path[1:]) + ('index.html' if url.path.endswith('/') else ''), unquote(url.fragment)))
    for dest, anchor in links:
        require(dest in files and (not anchor or anchor in ids.get(dest,set())), (dest,anchor))

if __name__ == '__main__':
    folder = Path('public')
    files = {}
    for p in folder.rglob('*'):
        require(not p.is_symlink(), p)
        if p.is_file():
            files[p.relative_to(folder).as_posix()] = p.read_bytes()
    check(files)
    version = sys.argv[1] if len(sys.argv)>1 else 'local'
    require(re.fullmatch('[a-z0-9]+',version), 'version')
    out = Path('website-'+version+'.zip')
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name in sorted(files):
            z.writestr(zipfile.ZipInfo(name),files[name])
    with zipfile.ZipFile(out) as z:
        unpacked = {n:z.read(n) for n in z.namelist()}
        require(unpacked == files, 'round trip')
        check(unpacked)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    Path(str(out)+'.sha256').write_bytes(f'{digest}  {out}\n'.encode())
    print(len(files), 'files checked', digest)
