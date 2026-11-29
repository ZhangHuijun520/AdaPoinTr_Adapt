import json,os,sys
from pathlib import Path
Path('worker_observed.json').write_text(json.dumps(dict(argv=sys.argv[1:],GPU=os.environ['CUDA_VISIBLE_DEVICES'],isolated=sys.flags.isolated,no_site=sys.flags.no_site,no_bytecode=sys.dont_write_bytecode)))
