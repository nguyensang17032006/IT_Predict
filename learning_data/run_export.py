"""Rebuild CSV projections without network access."""
import argparse, os, json
from pathlib import Path
from .run_sync import BASE, read, write, export
from .exporter import expire

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=BASE/'processed/unified'); a=p.parse_args()
    path=a.output/'state.json'
    if not path.is_file(): p.error('state.json not found; run sync first')
    lock=a.output/'sync.lock'
    try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError: raise SystemExit('Sync locked')
    os.close(fd)
    try:
        state=read(path); expired=expire(state)
        if expired: write(path,state)
        report=export(state,a.output); report['expired_youtube']=expired
        print(json.dumps(report,ensure_ascii=False,indent=2))
    finally: lock.unlink(missing_ok=True)
if __name__=='__main__': main()
