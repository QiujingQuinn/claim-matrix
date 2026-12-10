"""Lossless JSON scalar transport for browser forms (JS numbers lose int/float types)."""
import json
from .engine import Matrix,loads,InvalidMatrix
from copy import deepcopy

def encode(data):
    if data is None:return None
    d=Matrix(data).data
    for r in d['claims']:
        r['value']=json.dumps(r['value'],ensure_ascii=False,allow_nan=False)
        r['qualifiers']={k:json.dumps(v,ensure_ascii=False,allow_nan=False) for k,v in r['qualifiers'].items()}
    return d

def decode(data):
    d=deepcopy(data)
    try:
        for r in d['claims']:
            if type(r['value']) is not str or any(type(v) is not str for v in r['qualifiers'].values()):raise InvalidMatrix('editor scalar encoding required')
            r['value']=loads(r['value']);r['qualifiers']={k:loads(v) for k,v in r['qualifiers'].items()}
        return Matrix(d).data
    except (KeyError,TypeError,AttributeError) as e:raise InvalidMatrix('invalid editor snapshot') from e
