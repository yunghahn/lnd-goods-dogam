# Sets each item's thumb path from the image files present. Run after updating data/*.json.
import json,os
R=os.path.dirname(os.path.abspath(__file__))
for c in ['luchen','xiaoyi']:
    f=f'{R}/data/{c}.json';d=json.load(open(f));n=0
    for it in d:
        for p in [f'img/{c}/{it["id"]}.webp',f'img/series/{it["id"]}.webp']:
            if os.path.exists(f'{R}/{p}'): it['thumb']=p;n+=1;break
        else: it['thumb']=''
    json.dump(d,open(f,'w'),ensure_ascii=False,separators=(',',':'))
    print(c,len(d),'items',n,'thumbs')
