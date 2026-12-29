#!/usr/bin/env python3
"""Build a local SQLite FTS5 index and retrieve short line-referenced passages."""
import argparse, re, sqlite3, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def chunks(s, max_chars=3500, overlap=3):
    lines=s.splitlines(); i=0
    while i<len(lines):
        j=i; count=0
        while j<len(lines) and j-i<80 and count+len(lines[j])+1<=max_chars:
            count+=len(lines[j])+1;j+=1
        if j==i:
            # Bound snippets even for minified code; do not silently pretend to index all characters.
            yield i+1,i+1,lines[i][:max_chars];i+=1;continue
        yield i+1,j,'\n'.join(lines[i:j]);i=max(i+1,j-overlap) if j<len(lines) else j

def build(corpus,db):
    db=Path(db);db.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(db) as c:
        c.execute('DROP TABLE IF EXISTS passages');c.execute('CREATE VIRTUAL TABLE passages USING fts5(path, start UNINDEXED, end UNINDEXED, body, tokenize="unicode61")')
        count=0; seen=set()
        for p in sorted(Path(corpus).rglob('*')):
            if not p.is_file() or p.is_symlink() or p.resolve()==db.resolve() or p.name.startswith('manifest') or p.stat().st_size>4*1024**2: continue
            try:
                b=p.read_bytes()
                if b'\0' in b:continue
                s=b.decode('utf-8-sig'); digest=hashlib.sha256(b).digest()
                if digest in seen:continue
                seen.add(digest)
            except (OSError,UnicodeError):continue
            path=p.relative_to(corpus).as_posix()
            rows=[(path,a,z,text) for a,z,text in chunks(s) if text.strip()]
            c.executemany('INSERT INTO passages VALUES (?,?,?,?)',rows);count+=len(rows)
        return count

def search(db,q,limit=6):
    tokens=re.findall(r'\w+',q,flags=re.UNICODE)[:18]
    if not tokens:return []
    expr=' OR '.join('"'+t+'"' for t in tokens)
    with sqlite3.connect(db) as c:
        return c.execute('SELECT path,start,end,substr(body,1,3500) FROM passages WHERE passages MATCH ? ORDER BY bm25(passages, 2.0,0,0,1.0) LIMIT ?', (expr,min(20,max(1,limit)))).fetchall()

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--db',type=Path,default=ROOT/'search.sqlite')
    s=a.add_subparsers(dest='command',required=True);b=s.add_parser('build');b.add_argument('corpus',type=Path);q=s.add_parser('query');q.add_argument('query');q.add_argument('--limit',type=int,default=6)
    o=a.parse_args()
    if o.command=='build':print('Indexed',build(o.corpus,o.db),'passages')
    else:
        for p,x,y,t in search(o.db,o.query,o.limit):print(f'\n--- {p}:{x}-{y} ---\n{t}')
if __name__=='__main__':main()
