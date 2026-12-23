import json
import os
from pathlib import Path
from build import catalog

rows = json.loads(os.environ['MATRIX'])['include']
for row in rows:
    app, target = row['app'], row['target']
    catalog['apps'][app]['revision'][target]
    dest = Path('.work/build', app, target)
    dest.parent.mkdir(parents=True, exist_ok=True)
    source = Path(f'incoming/pkg-{app}-{target}')
    # download-artifact extracts a single match directly into its output folder.
    if len(rows) == 1 and not source.exists():
        source = Path('incoming')
    source.rename(dest)
