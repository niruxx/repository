import json
import os
from pathlib import Path
from build import catalog

for row in json.loads(os.environ['MATRIX'])['include']:
    app, target = row['app'], row['target']
    catalog['apps'][app]['revision'][target]
    dest = Path('.work/build', app, target)
    dest.parent.mkdir(parents=True, exist_ok=True)
    Path(f'incoming/pkg-{app}-{target}').rename(dest)
