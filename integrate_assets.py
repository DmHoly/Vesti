"""Run from the Vesti repository root. Existing HTML is backed up."""
from pathlib import Path
import json, shutil
from PIL import Image
root=Path.cwd(); assets=root/'assets'; manifest=json.loads((assets/'manifest.json').read_text())
for e in manifest:
 with Image.open(assets/e['file']) as im:
  assert im.size==(e['width'],e['height']),e['file']
  if e['transparent']: assert 'A' in im.getbands() and im.getchannel('A').getextrema()[0]==0,e['file']
p=root/'vesti/web/index.html'; s=p.read_text(); original=s
old="let useAssets = localStorage.getItem('vesti_assets')==='1';"
new="let useAssets = localStorage.getItem('vesti_assets')!=='0';"
if old in s:s=s.replace(old,new,1)
elif new not in s:raise SystemExit('Unknown frontend version: asset toggle not found')
marker="  const h = S.hives.filter(x=>x.target===s.name);"
addition='''
  const portrait = useAssets && s.kind ? `<img src="/assets/planets/portrait_${encodeURIComponent(s.kind)}.png" alt="" style="width:96px;height:96px;object-fit:cover;float:left;margin:0 10px 6px 0;border-radius:8px" onerror="this.remove()">` : '';
'''
if 'const portrait = useAssets && s.kind' not in s:
 start=s.index('function renderSysInfo(){'); end=s.index('\n}',start); part=s[start:end]; assert marker in part;part=part.replace(marker,marker+addition,1);part=part.replace('el.innerHTML = `<b style=', 'el.innerHTML = portrait + `<b style=',1);s=s[:start]+part+s[end:]
if s!=original:
 backup=p.with_suffix('.html.pre-assets');
 if not backup.exists():shutil.copy2(p,backup)
 p.write_text(s)
print(f'{len(manifest)} assets validated; frontend updated (or already patched).')
