"""Materialized immutable dictionary snapshots; no retained delta ancestry."""
from dataclasses import dataclass
from .flatbuffer import FormatError

@dataclass(frozen=True)
class _List:
    values: tuple

@dataclass(frozen=True)
class _Struct:
    items: tuple

def _freeze(value):
    if isinstance(value, list):return _List(tuple(_freeze(v) for v in value))
    if isinstance(value, dict):return _Struct(tuple((k,_freeze(v)) for k,v in value.items()))
    return value

def _export(value):
    if isinstance(value,_List):return [_export(v) for v in value.values]
    if isinstance(value,_Struct):return {k:_export(v) for k,v in value.items}
    return value

@dataclass(frozen=True)
class Snapshot:
    values: tuple
    def __len__(self):return len(self.values)
    def value(self,i):
        if not 0<=i<len(self.values):raise IndexError(i)
        value=self.values[i]
        return _export(value) if isinstance(value,(_List,_Struct)) else value

class Dictionaries:
    def __init__(self):self.current={};self.revisions={}
    def install(self,key,array,delta):
        if delta and key not in self.current:raise FormatError("delta without base")
        added=tuple(_freeze(array.value(i)) for i in range(len(array)))
        values=self.current[key].values+added if delta else added
        value=Snapshot(values)
        self.current={**self.current,key:value};self.revisions[key]=self.revisions.get(key,0)+1
