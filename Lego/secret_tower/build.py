"""Write model.json and index.html."""
import json, os
from design import HERE, model

text = json.dumps(model(), separators=(',', ':'))
open(os.path.join(HERE, 'model.json'), 'w').write(text)
page = open(os.path.join(HERE, 'template.html')).read()
assert page.count('__MODEL__') == 1
open(os.path.join(HERE, 'index.html'), 'w').write(page.replace('__MODEL__', text))
