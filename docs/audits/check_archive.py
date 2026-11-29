"""验证归档哈希与 Markdown 文件链接；不执行历史脚本或访问网络。"""
from pathlib import Path
import hashlib
import json
import re
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[2]
archive = root / 'docs/audits'
manifest = json.loads((archive / 'manifest.json').read_text())
mapping = {str(root / m['source']): root / m['destination'] for m in manifest}
errors = []
for m in manifest:
    p = root / m['destination']
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != m['sha256']:
        errors.append(f"hash: {p}")
links = 0
mapped = 0
for p in archive.rglob('*.md'):
    text = re.sub(r'```.*?```', '', p.read_text(), flags=re.S)
    targets = re.findall(r'!?\[[^\]\n]*\]\((<[^>]*>|[^\s)]+)(?:\s+"[^"]*")?\)', text)
    targets += re.findall(r'^\s*\[[^\]]+\]:\s*(\S+)', text, re.M)
    for target in targets:
        target = target.strip('<>')
        u = urlsplit(target)
        if u.scheme or u.netloc or not u.path:
            continue
        q = Path(unquote(u.path))
        if q.is_absolute():
            if str(q) in mapping:
                q = mapping[str(q)]
                mapped += 1
            else:
                errors.append(f"unmapped absolute: {p}: {target}")
                continue
        else:
            q = p.parent / q
        links += 1
        if not q.exists():
            errors.append(f"link: {p}: {target}")
result = dict(files_hashed=len(manifest), local_links=links,
              historical_absolute_links_resolved_by_manifest=mapped, errors=errors)
print(json.dumps(result, ensure_ascii=False, indent=2))
raise SystemExit(bool(errors))
