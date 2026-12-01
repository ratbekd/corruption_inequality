"""Strict reader for little-endian, classic byte-compressed SPSS system files.

Fallback for this runtime, not a replacement for a general SPSS library.
Rejects unsupported compression and dictionary record types. Uses dictionary
positions and long-name mappings; it does not infer variables from values.
"""

# UTF-8 text output on Windows, including child Python processes.
import os as _utf8_os
import sys as _utf8_sys
_utf8_os.environ['PYTHONUTF8'] = '1'
_utf8_os.environ['PYTHONIOENCODING'] = 'utf-8'
for _utf8_stream in (_utf8_sys.stdout, _utf8_sys.stderr):
    if hasattr(_utf8_stream, 'reconfigure'):
        _utf8_stream.reconfigure(encoding='utf-8', errors='backslashreplace')
from pathlib import Path
import struct,json,sys
import numpy as np
import pandas as pd

def dictionary(path):
 f=Path(path).open('rb');header=f.read(176)
 if header[:4]!=b'$FL2':raise ValueError('Only classic $FL2 SPSS files are supported')
 layout,units,compression,weight,ncases,bias=struct.unpack('<5id',header[64:92])
 if layout!=2 or compression not in [0,1] or ncases<0:raise ValueError('Unsupported byte order, compression or unknown case count')
 variables=[];extensions={};labels=[];current_labels=None
 def integer():
  b=f.read(4)
  if len(b)!=4:raise ValueError('Truncated dictionary')
  return struct.unpack('<i',b)[0]
 while True:
  kind=integer()
  if kind==2:
   typ,has,nmiss,fmt,writefmt=struct.unpack('<5i',f.read(20));name=f.read(8).decode('ascii').strip();label=''
   if has:
    ln=integer();label=f.read(ln).decode('utf-8',errors='replace');f.read((-ln)%4)
   missing=list(struct.unpack('<'+'d'*abs(nmiss),f.read(abs(nmiss)*8))) if nmiss else []
   variables.append(dict(index=len(variables),short_name=name,type=typ,label=label,missing_count=nmiss,missing_values=missing))
  elif kind==3:
   current_labels=[]
   for _ in range(integer()):
    raw=f.read(8);ln=f.read(1)[0];label=f.read(ln).decode('utf-8',errors='replace');f.read((-(ln+1))%8)
    current_labels.append((struct.unpack('<d',raw)[0],label))
  elif kind==4:
   indexes=[integer()-1 for _ in range(integer())]
   if current_labels is None:raise ValueError('Value-label index without labels')
   labels.append(dict(indexes=indexes,values=current_labels));current_labels=None
  elif kind==6:f.read(integer()*80)
  elif kind==7:
   subtype,size,count=struct.unpack('<3i',f.read(12));raw=f.read(size*count)
   if len(raw)!=size*count:raise ValueError('Truncated dictionary extension')
   extensions[subtype]=raw
  elif kind==999:
   filler=integer()
   if filler!=0:raise ValueError('Unexpected dictionary terminator')
   break
  else:raise ValueError(f'Unsupported dictionary record {kind}')
 if len(variables)!=units:raise ValueError('Dictionary unit count differs from file header')
 encoding=extensions.get(20,b'UTF-8').decode('ascii').strip('\x00')
 longnames=dict(x.split('=',1) for x in extensions.get(13,b'').decode('utf-8').rstrip('\x00').split('\t') if '=' in x)
 for v in variables:v['name']=longnames.get(v['short_name'],v['short_name'])
 offset=f.tell();f.close()
 return dict(units=units,ncases=ncases,compression=compression,bias=bias,data_offset=offset,
             encoding=encoding,variables=variables,value_labels=labels)

def decode(data,total,bias):
 out=np.empty(total,dtype='<f8');i=0;p=0;unpack=struct.unpack_from;blank=unpack('<d',b' '*8)[0]
 while i<total:
  codes=data[p:p+8]
  if len(codes)!=8:raise ValueError('Compressed data ended before the declared number of units')
  p+=8
  for code in codes:
   if code==0:continue
   if code==252:
    if i!=total:raise ValueError('End marker before declared case count')
    break
   if i>=total:
    if code not in [0,252]:raise ValueError('Unexpected values after the final declared case')
    continue
   if code<=251:out[i]=code-bias
   elif code==253:
    if p+8>len(data):raise ValueError('Truncated literal unit')
    out[i]=unpack('<d',data,p)[0];p+=8
   elif code==254:out[i]=blank
   elif code==255:out[i]=np.nan
   else:raise ValueError(code)
   i+=1
 # Remaining stream can contain only padding, an end marker, or no bytes.
 if any(x not in [0,252] for x in data[p:]):raise ValueError('Unconsumed non-padding data after declared case count')
 return out,p

def read_sav(path,usecols=None):
 meta=dictionary(path);raw=Path(path).read_bytes()[meta['data_offset']:]
 total=meta['units']*meta['ncases']
 if meta['compression']==1:arr,consumed=decode(raw,total,meta['bias'])
 else:
  if len(raw)!=total*8:raise ValueError('Uncompressed data size mismatch')
  arr=np.frombuffer(raw,dtype='<f8').copy();consumed=len(raw)
 arr=arr.reshape(meta['ncases'],meta['units']);cols={};chosen=set(x.upper() for x in usecols) if usecols else None
 for v in meta['variables']:
  if v['type']<0 or (chosen is not None and v['name'].upper() not in chosen):continue
  ix=v['index']
  if v['type']==0:
   x=arr[:,ix].copy();x[x==-np.finfo(float).max]=np.nan;cols[v['name']]=x
  else:
   n=(v['type']+7)//8
   if n>32:raise ValueError('Very long selected strings are unsupported')
   b=np.ascontiguousarray(arr[:,ix:ix+n]).view('S'+str(n*8)).ravel()
   cols[v['name']]=[bytes(z)[:v['type']].decode(meta['encoding'],errors='strict').rstrip(' \x00') for z in b]
 meta['decoded_units']=total;meta['compressed_bytes_consumed']=consumed
 result=pd.DataFrame(cols)
 if chosen is not None and not chosen<=set(x.upper() for x in result):raise ValueError('Required variables absent from dictionary')
 return result,meta

if __name__=='__main__':
 path=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
 needed=['COUNTRY','RESPNO','URBRUR','WITHINWT_HH','Q6E','Q39B']+[p+s for p in ['Q40','Q41','Q42','Q43'] for s in ['A','B','C']]+['Q41E','Q41F','Q41G','Q41H']
 d,m=read_sav(path,needed);d.to_csv(out/'afro_round9_selected.csv',index=False)
 (out/'sav_dictionary_audit.json').write_text(json.dumps(m,indent=2)+'\n', encoding='utf-8')
 print('Decoded',len(d),'cases and',len(d.columns),'selected variables',flush=True)
 print(d.head(2).to_string(index=False),flush=True)
