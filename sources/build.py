"""zarez.py (the drawing, as code) -> build/Zarez.ttf, one variable font. Then run release.py."""
import importlib.util,pathlib,shutil,sys,re,tempfile,traceback,logging
import ufoLib2; from ufoLib2.objects import Font
from fontTools.svgLib.path import parse_path
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.pointPen import SegmentToPointPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.designspaceLib import DesignSpaceDocument,SourceDescriptor,AxisDescriptor,InstanceDescriptor
from fontTools import agl
logging.disable(logging.ERROR); H=pathlib.Path(__file__).resolve().parent.parent
def nm(k):
    b,_,s=k.partition('.') if len(k)>1 else (k,'',''); n='space' if b==' ' else 'uni%04X'%ord(b) if len(b)==1 else b; return n+('.'+s if s else '')
def area(v):
    a=0;p=None;st=None
    for op,ar in v:
        for q in ar:
            if p is None: p=st=q
            else: a+=p[0]*q[1]-q[0]*p[1]; p=q
    return a+(p[0]*st[1]-st[0]*p[1])
def main():
    s=importlib.util.spec_from_file_location('zarez',H/'sources/zarez.py'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)
    SZ=getattr(m,'SIZES',None); MS=[(w,s) for s in SZ for w in m.MASTERS] if SZ else list(m.MASTERS); G={x:(m.glyphs(*x) if SZ else m.glyphs(x)) for x in MS}; ref=MS[0]; bad=[]
    for w in MS[1:]:
        if set(G[w])!=set(G[ref]): bad.append(f'glyphs only in one of {ref} and {w}: {"".join(set(G[w])^set(G[ref]))[:80]}')
    rec={}
    for w,g in G.items():
        for k,(a,cs) in g.items():
            out=[]
            for c in cs:
                hole=c.lstrip().startswith('-'); r=RecordingPen()
                try: parse_path(c.lstrip().lstrip('-'),r)
                except Exception as e: bad.append(f'{k} at {w}: path not readable ({e}): {c[:70]}'); continue
                v=[(o,x) for o,x in r.value if o!='endPath']
                if v and v[-1][0]!='closePath': v.append(('closePath',()))
                if len(v)>2 and v[-2][0]=='lineTo' and v[-2][1][0]==v[0][1][0]: v.pop(-2)
                out.append((v,hole))
            rec[w,k]=(a,out)
    for k in G[ref]:
        A=[[o for o,_ in v] for v,_ in rec[ref,k][1]]
        for w in MS[1:]:
            if (w,k) in rec and [[o for o,_ in v] for v,_ in rec[w,k][1]]!=A: bad.append(f'{k}: other structure at {w} than at {ref}: '+' / '.join(''.join(o[0] for o in x) for x in A)[:90]+' against '+' / '.join(''.join(o[0] for o,_ in v) for v,_ in rec[w,k][1])[:90])
    if bad: raise SystemExit('\n'.join(bad[:25])+(f'\n… and {len(bad)-25} more' if len(bad)>25 else ''))
    T=H/'build/ufo'; shutil.rmtree(T,ignore_errors=True); T.mkdir(parents=True); ds=DesignSpaceDocument(); ax=AxisDescriptor(); ax.name='Weight';ax.tag='wght';ax.minimum,ax.default,ax.maximum=min(m.MASTERS),min(m.MASTERS),max(m.MASTERS); ds.addAxis(ax)
    if SZ: o=AxisDescriptor(); o.name='Size';o.tag='opsz';o.minimum,o.default,o.maximum=min(SZ),min(SZ),max(SZ); ds.addAxis(o)
    loc=lambda x:{'Weight':x[0],'Size':x[1]} if SZ else {'Weight':x}
    pass; M=m.METRICS
    dirs={k:[] for k in G[ref]}
    tn=[k for k in G[ref] if k.endswith('.tnum')]; fea=getattr(m,'FEATURES','')+(('\nfeature tnum {'+''.join(f'sub {nm(k[0])} by {nm(k)};' for k in tn)+'} tnum;') if tn and 'feature tnum' not in getattr(m,'FEATURES','') else '')
    for w,g in G.items():
        f=Font(); i=f.info; i.familyName='Font'; i.styleName=(lambda a:a)({400:'Regular',500:'Medium',600:'SemiBold',700:'Bold',800:'ExtraBold'}.get(w,'-'.join(map(str,w)) if SZ else str(w))); i.unitsPerEm=m.UPM; i.ascender=round(M['ascender']);i.descender=round(M['descender']);i.xHeight=round(M['xheight']);i.capHeight=round(M['capheight'])
        i.openTypeHheaAscender=i.openTypeOS2TypoAscender=i.ascender;i.openTypeHheaDescender=i.openTypeOS2TypoDescender=i.descender;i.openTypeHheaLineGap=i.openTypeOS2TypoLineGap=0;i.openTypeOS2WinAscent=max(1100,i.ascender);i.openTypeOS2WinDescent=max(300,-i.descender)
        for k in G[ref]:
            a,cs=rec[w,k]; o=f.newGlyph(nm(k)); o.width=round(a)
            if len(k)==1: o.unicodes=[ord(k)]+([0xA0] if k==' ' and '\u00a0' not in g else [])
            for n,(v,hole) in enumerate(cs):
                if len(dirs[k])<=n: dirs[k].append((area(v)>0)==hole)            # one decision for all masters: solid runs one way, a hole the other
                sp=SegmentToPointPen(o.getPointPen()); r=RecordingPen(); r.value=v; r.replay(ReverseContourPen(sp) if dirs[k][n] else sp)
        n=0
        for (l,r),val in ((m.kern(*w) if SZ else m.kern(w)) if hasattr(m,'kern') else {}).items():
            l=[nm(x) for x in l if x in g]; r=[nm(x) for x in r if x in g]
            for x in l:
                for y in r: f.kerning[(x,y)]=round(val)
        f.features.text=fea; p=T/f"Font-{'-'.join(map(str,w)) if SZ else w}.ufo"; f.save(p); sd=SourceDescriptor(); sd.path=str(p);sd.name=f'm{w}';sd.location=loc(w);sd.familyName='Font';sd.styleName=i.styleName; ds.addSource(sd)
    for w,n in ((400,'Regular'),(500,'Medium'),(600,'SemiBold'),(700,'Bold'),(800,'ExtraBold')): z=InstanceDescriptor(); z.familyName='Font';z.styleName=n;z.location=loc((w,min(SZ))) if SZ else {'Weight':w}; min(m.MASTERS)<=w<=max(m.MASTERS) and ds.addInstance(z)
    ds.write(T/'Font.designspace'); from fontmake.font_project import FontProject
    (H/'build').mkdir(exist_ok=True); FontProject().run_from_designspace(str(T/'Font.designspace'),output=['variable'],output_path=str(H/'build/Zarez.ttf'),flatten_components=True)
    from fontTools.ttLib import TTFont; from fontTools.varLib.instancer import setMacOverlapFlags
    f=TTFont(str(H/'build/Zarez.ttf')); setMacOverlapFlags(f['glyf']); f.save(str(H/'build/Zarez.ttf'))          # letters are put together from parts that overlap: says so, or some browsers draw hairlines where they meet
    print('build/Zarez.ttf')
try: main()
except SystemExit as e: print(e); sys.exit(1 if str(e) else 0)
except Exception: t=traceback.format_exc().replace(str(H),''); print(t[-1500:]); sys.exit(1)
