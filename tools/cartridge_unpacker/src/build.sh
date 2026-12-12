#!/bin/bash
# body (RU) + strings per language + frames -> out/cartridge_unpacker[_en|_de].sh
cd "$(dirname "$0")"
python3 - <<'PY'
import re
body=open('body.sh').read()
a=body.index('# >>> STRINGS\n')+len('# >>> STRINGS\n'); b=body.index('# <<< STRINGS')
ru=body[a:b]
# every language must define the same variables
names=lambda t:sorted(set(re.findall(r'^(T_[A-Z_0-9]+)=',t,re.M)))
frames=open('header/frames.b64').read()
for suf,lang in (('',None),('_en','lang/en.txt'),('_de','lang/de.txt')):
    s=ru if lang is None else open(lang).read()
    assert names(s)==names(ru),(suf,set(names(ru))^set(names(s)))
    out=body[:a]+s+body[b:]
    if suf: out=out.replace('MENU_DIR/cartridge_unpacker.desktop','MENU_DIR/cartridge_unpacker%s.desktop'%suf).replace('MENU_DIR/cartridge_unpacker_fs.desktop','MENU_DIR/cartridge_unpacker_fs%s.desktop'%suf)
    open('../cartridge_unpacker%s.sh'%suf,'w').write(out.rstrip('\n')+'\n\n__CU_FRAMES__\n'+frames)
PY
chmod +x ../*.sh
