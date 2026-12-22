"""Regenerates data/images.json keys from the dataset, keeping any URLs you already set."""
import json,re,pathlib
R=pathlib.Path(__file__).parent.parent; slug=lambda n:re.sub(r'[^a-z0-9]+','-',re.sub(r'\s*\(.*?\)','',n.lower())).strip('-')
f=R/'data/images.json'; old=json.loads(f.read_text()) if f.exists() else {}
D=json.load(open(R/'data/dishes.json')); Rs=json.load(open(R/'data/restaurants.json')); P='REPLACE_WITH_IMAGE_URL'
out={'_help':'Replace REPLACE_WITH_IMAGE_URL with an https image URL or a /path served by this app. Unset values show a generated placeholder.',
 'dishes':{k:old.get('dishes',{}).get(k,P) for k in sorted({slug(d['name']) for d in D})},
 'restaurants':{k:old.get('restaurants',{}).get(k,P) for k in sorted({'restaurant-'+slug(r['cuisine']) for r in Rs}|{'restaurant-placeholder'})}}
f.write_text(json.dumps(out,indent=1)); print(len(out['dishes']),'dish keys',len(out['restaurants']),'restaurant keys')
