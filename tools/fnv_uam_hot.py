"""Offline FNV UAM input optimization. Python 3.14. Publish only an isolated A/B cache."""
import argparse, csv, functools, hashlib, re, struct
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from compression import zstd
import fnv_tune_dksh as tune

HOT = {'ps_A445FD7CDD438E57', 'ps_844BAE2F60C5E50D', 'ps_0688F1383870A3E8'}
# Narrow patterns: only temporaries from the generated texture unpacking sequence.
BRANCH = re.compile(r'bool (_\d+);\s+if \(\((_\d+) \| (_\d+)\) == 0u\)\s+\{\s+\1 = (_\d+) != 0;\s+\}\s+else\s+\{\s+\1 = true;\s+\}')
BIT = re.compile(r"\(\(\((_\d+|g_UboShared\.v\[\d+u\]\.[xyzw]) & 31u\) >> 4u\) & 1u\)")

# A channel descriptor has four width bits and one sign bit. Its shift
# count is always 0..16, so no wrapping is possible. Require the same
# descriptor in both terms and match only the generated uint expression.
WIDTH = re.compile(r"\(\(\(\((_\d+|g_UboShared\.v\[\d+u\]\.[xyzw]) & 15u\) \+ 1u\) - \(\(\(\1 & 31u\) >> 4u\) & 1u\)\) & 31u\)")

def options(text):
    # For integer a,b,c, a|b!=0 or c!=0 iff the combined mask is nonzero.
    folded = BRANCH.sub(r'bool \1 = (\2 | \3 | uint(\4)) != 0u;', text)
    if folded != text:
        yield 'mask', folded
    # Only bit 4 survives the final AND. Try shorter prefixes too when
    # changing all uses increases live registers on Maxwell.
    count = len(BIT.findall(folded))
    if count:
        for n in sorted({1, count, max(1,count//2), max(1,count-2)}, reverse=True):
            yield 'bit4-'+str(n), BIT.sub(r'((\1 >> 4u) & 1u)', folded, count=n)
    # Test these last so every candidate must beat the previous RC winner.
    if WIDTH.search(folded):
        for label, expr in (
            ('width', r'(((\1 & 15u) + 1u) - ((\1 >> 4u) & 1u))'),
            ('width-sign', r'((\1 & 15u) + uint((\1 & 16u) == 0u))'),
        ):
            yield label, WIDTH.sub(expr, folded)

def sources(path):
    data = path.read_bytes()
    magic,version,num,size,table,body,_,_ = struct.unpack_from('<4s7I',data)
    if (magic,version)!=(b'BDKG',1): raise ValueError(path)
    dictionary=zstd.ZstdDict(data[32:32+size])
    for i in range(num):
        h,off,n,length,stage=struct.unpack_from('<Q4I',data,table+i*56)
        if stage!=4: continue
        raw=zstd.decompress(data[body+off:body+off+n],zstd_dict=dictionary)
        if len(raw)!=length: raise ValueError(h)
        yield f'ps_{h:016X}',raw.decode()

def interface(code):
    magic,_,ctrl,length,p,num=struct.unpack_from('<4s5I',code)
    if magic!=b'DKSH' or num!=1 or len(code)!=ctrl+length: raise ValueError('DKSH')
    # Fragment program type, entrypoint, early-Z, coverage, sample and output metadata.
    return code[p:p+8],code[p+24:p+52]

def optimize(item):
    name,key,src,old=item
    orig=tune.metrics(old)
    best,code,tag=orig,old,'keep'
    if orig[2] or orig[5]:
        return name,key,orig,best,'scratch-protected',old
    def compile_one(text,flags):
        _,binary,error=tune.compile_with_flags(key,'frag',text.encode(),flags)
        if not binary: raise RuntimeError(f'{name} {key:X}: {error}')
        return binary
    # Reject toolchain drift and previously customized variants.
    if compile_one(src,1471)!=old:
        return name,key,orig,best,'custom-protected',old
    for label,text in options(src):
        for flags in (1471,12223,52671):
            candidate=compile_one(text,flags)
            if candidate==old or interface(candidate)!=interface(old): continue
            metrics=tune.metrics(candidate)
            if tune.improves(best,metrics):
                best,code,tag=metrics,candidate,f'{label}/{flags}'
    return name,key,orig,best,tag,code

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ['base','variants','output']: ap.add_argument(arg,type=Path)
    ap.add_argument('--secondary', action='store_true',
                    help='Tune secondary PS families on top of the tested cache')
    args=ap.parse_args()
    targets = {'ps_2B2C2D6BABCF1042', 'ps_59FD9239A89E9E67', 'ps_2D70CB7F85F14CFB',
               'ps_6CCC50CFFD132933', 'ps_7745277BEFC10A46'} if args.secondary else HOT
    dest=args.output
    dest.mkdir(parents=True,exist_ok=False)
    name='deko3d_shaders.bin'
    base=tune.cache.read_cache(str(args.base/name))
    if not base or tune.cache_index(base)!=(args.base/(name+'.idx')).read_bytes():
        raise ValueError('base index mismatch')
    tune.stats.TABLE=tune.stats.opcode_table()
    tune.stats.classify=functools.lru_cache(maxsize=65536)(tune.stats.classify)
    srcs=dict(sources(args.base/'deko3d_glsl.bin'))
    work={}
    for line in list(sorted(targets))+args.variants.read_text().splitlines():
        shader,_,spec=line.strip().partition(' ')
        if shader not in targets: continue
        defines=''.join(f'#define SPIRV_CROSS_CONSTANT_ID_{a} {b}u\n'
                        for a,b in (pair.split('=') for pair in spec.split(',') if pair))
        text=tune.cache.variant_text(srcs[shader],defines)
        key=tune.cache.fnv1a64(text.encode())
        if key in base: work[key]=(shader,key,text,base[key])
    if {w[0] for w in work.values()}!=targets: raise ValueError('missing hot shader')
    print(len(work),'variants matched',flush=True)
    changed={}
    with (dest/'results.tsv').open('w',newline='') as f, ThreadPoolExecutor(5) as pool:
        writer=csv.writer(f,delimiter='\t')
        writer.writerow(['shader','key','pass','old_metrics','new_metrics'])
        for shader,key,old,new,tag,binary in pool.map(optimize,work.values()):
            writer.writerow([shader,f'{key:016X}',tag,old,new])
            f.flush()
            if binary!=base[key]: changed[key]=binary
    if not changed: raise ValueError('no improvement')
    out=dest/'SD/switch/fnv-nx'
    out.mkdir(parents=True)
    result=base|changed
    with (out/name).open('wb') as f:
        f.write(b'BDKC'+struct.pack('<I',1)+tune.cache.TAG)
        for key,code in result.items():
            f.write(struct.pack('<QI',key,len(code)))
            f.write(code)
    idx=out/(name+'.idx')
    idx.write_bytes(tune.cache_index(result))
    verify=tune.cache.read_cache(str(out/name))
    if verify!=result or tune.cache_index(verify)!=idx.read_bytes(): raise ValueError('verification')
    (dest/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in (out/name,idx)))
    print(len(changed),'changed;',len(verify),'verified')
if __name__=='__main__': main()
