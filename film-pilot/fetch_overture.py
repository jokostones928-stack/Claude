# Unduh bangunan + jalan dari Overture Maps (turunan OpenStreetMap) untuk satu kotak area.
import sys, json, time, s3fs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
S,W,N,E = -6.2000,106.8180,-6.1885,106.8285
REL="overturemaps-us-west-2/release/2026-12-16.0"
fs=s3fs.S3FileSystem(anon=True)
def files_for(theme,typ):
    files=fs.ls(f"{REL}/theme={theme}/type={typ}/")
    files=[f for f in files if f.endswith(".parquet")]
    def chk(f):
        md=pq.ParquetFile(fs.open(f,block_size=1<<20, cache_type="readahead")).metadata
        # cari row group yang memotong area
        sch=md.schema.to_arrow_schema()
        idx={md.row_group(0).column(i).path_in_schema:i for i in range(md.num_columns)}
        hits=[]
        for r in range(md.num_row_groups):
            rg=md.row_group(r)
            st=lambda k: rg.column(idx[k]).statistics
            if st("bbox.xmin").min<=E and st("bbox.xmax").max>=W and st("bbox.ymin").min<=N and st("bbox.ymax").max>=S:
                hits.append(r)
        return f,hits
    with ThreadPoolExecutor(16) as ex: res=list(ex.map(chk,files))
    return [(f,h) for f,h in res if h]
def load(theme,typ,cols):
    out=[]
    for f,hits in files_for(theme,typ):
        print(theme,typ,f.split('/')[-1],hits,flush=True)
        pf=pq.ParquetFile(fs.open(f,block_size=4<<20))
        for r in hits:
            t=pf.read_row_group(r,columns=cols+["bbox"])
            b=t["bbox"]
            m=pc.and_(pc.and_(pc.less_equal(pc.struct_field(b,"xmin"),E),pc.greater_equal(pc.struct_field(b,"xmax"),W)),
                      pc.and_(pc.less_equal(pc.struct_field(b,"ymin"),N),pc.greater_equal(pc.struct_field(b,"ymax"),S)))
            out+=t.filter(m).drop(["bbox"]).to_pylist()
    return out
import shapely.wkb as wkb
from shapely.geometry import mapping
t0=time.time()
res={}
for key,(theme,typ,cols) in {"buildings":("buildings","building",["id","geometry","height","num_floors","names","class"]),
        "segments":("transportation","segment",["id","geometry","subtype","class","names"]),
        "water":("base","water",["id","geometry","class"]),
        "land_use":("base","land_use",["id","geometry","class"])}.items():
    rows=load(theme,typ,cols)
    for r in rows:
        r["geometry"]=mapping(wkb.loads(r["geometry"]))
        n=r.get("names"); r["name"]=(n or {}).get("primary") if n else None; r.pop("names",None)
    res[key]=rows; print(key,len(rows),round(time.time()-t0),"s",flush=True)
json.dump(res,open("data/city.json","w"))
