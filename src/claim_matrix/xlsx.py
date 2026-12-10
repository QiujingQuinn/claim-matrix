"""Restricted, macro-free XLSX interchange. No formula calculation, network or extraction."""
import io,json,re,zipfile,xml.etree.ElementTree as ET,posixpath
from .engine import Matrix,InvalidMatrix,MAX_BYTES,TABLES,loads,MAX_ROWS
from .cli import FIELDS,TYPED
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
REL='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PKG='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'
LIMIT=16*1024*1024
MAX_XML_DEPTH=64
MAX_XML_NODES=300000

def xml_char(c):
    n=ord(c)
    return n in (9,10,13) or 0x20<=n<=0xD7FF or 0xE000<=n<=0xFFFD or 0x10000<=n<=0x10FFFF
SHEETS=('meta',*TABLES)
HEADERS={'meta':['schema_version','nature','as_of','single_value_predicates'],**FIELDS}
# Separate scalar type and scope fields for easier editing. Extra qualifiers/lists use JSON.
HEADERS['claims']=['claim_id','version','entity_id','predicate','value_type','value','unit','market','channel_scope','valid_from','valid_to_exclusive','extra_qualifiers','required_parts','status','publication_status','disclosable','next_review_at','owner']
BASE=('market','channel_scope','valid_from','valid_to_exclusive')
def j(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def tag(ns,s):return '{'+ns+'}'+s
def xml(e):return ET.tostring(e,encoding='utf-8',xml_declaration=True).replace(b'\r',b'&#13;')
def col(n):
    s=''
    while n:n,r=divmod(n-1,26);s=chr(65+r)+s
    return s

def rows(data,t):
    src=[{k:data[k] for k in HEADERS['meta']}] if t=='meta' else data[t]
    for item in src:
        r=dict(item)
        if t=='claims':
            q=r.pop('qualifiers');r.update({k:q[k] for k in BASE});r['extra_qualifiers']={k:v for k,v in q.items() if k not in BASE};r['value_type']={str:'text',int:'integer',float:'number',bool:'boolean'}[type(r['value'])]
        yield [str(r[k]) if type(r[k]) is str else j(r[k]) for k in HEADERS[t]]

def export_xlsx(data):
    data=Matrix(data).data
    if len(j(data).encode('utf-8'))>MAX_BYTES:raise InvalidMatrix('snapshot too large')
    b=io.BytesIO();ct=ET.Element(tag(CT,'Types'));rels=ET.Element(tag(PKG,'Relationships'));wb=ET.Element(tag(NS,'workbook'));sheets=ET.SubElement(wb,tag(NS,'sheets'));wr=ET.Element(tag(PKG,'Relationships'))
    for ext,typ in [('rels','application/vnd.openxmlformats-package.relationships+xml'),('xml','application/xml')]:ET.SubElement(ct,tag(CT,'Default'),Extension=ext,ContentType=typ)
    ET.SubElement(ct,tag(CT,'Override'),PartName='/xl/workbook.xml',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml')
    ET.SubElement(rels,tag(PKG,'Relationship'),Id='rId1',Type=REL+'/officeDocument',Target='xl/workbook.xml')
    with zipfile.ZipFile(b,'w',zipfile.ZIP_DEFLATED) as z:
        for i,t in enumerate(SHEETS,1):
            path=f'xl/worksheets/sheet{i}.xml';rid=f'rId{i}'
            ET.SubElement(ct,tag(CT,'Override'),PartName='/'+path,ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml')
            ET.SubElement(wr,tag(PKG,'Relationship'),Id=rid,Type=REL+'/worksheet',Target=f'worksheets/sheet{i}.xml')
            ET.SubElement(sheets,tag(NS,'sheet'),{'name':t,'sheetId':str(i),tag(REL,'id'):rid});ws=ET.Element(tag(NS,'worksheet'))
            views=ET.SubElement(ws,tag(NS,'sheetViews'));view=ET.SubElement(views,tag(NS,'sheetView'),workbookViewId='0');ET.SubElement(view,tag(NS,'pane'),ySplit='1',topLeftCell='A2',activePane='bottomLeft',state='frozen')
            cols=ET.SubElement(ws,tag(NS,'cols'));ET.SubElement(cols,tag(NS,'col'),min='1',max=str(len(HEADERS[t])),width='22',customWidth='1',style='1')
            sd=ET.SubElement(ws,tag(NS,'sheetData'))
            for ri,row in enumerate([HEADERS[t],*rows(data,t)],1):
                r=ET.SubElement(sd,tag(NS,'row'),r=str(ri))
                for ci,v in enumerate(row,1):
                    if len(v)>32767 or any(not xml_char(c) for c in v):raise InvalidMatrix('XLSX cell too long or contains invalid XML control characters')
                    c=ET.SubElement(r,tag(NS,'c'),r=f'{col(ci)}{ri}',t='inlineStr',s='2' if ri==1 else '1');st=ET.SubElement(c,tag(NS,'is'));ET.SubElement(st,tag(NS,'t'),{'{http://www.w3.org/XML/1998/namespace}space':'preserve'}).text=v
            z.writestr(path,xml(ws))
        ET.SubElement(ct,tag(CT,'Override'),PartName='/xl/styles.xml',ContentType='application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml')
        ET.SubElement(wr,tag(PKG,'Relationship'),Id='rIdStyles',Type=REL+'/styles',Target='styles.xml')
        style=f'<styleSheet xmlns="{NS}"><fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="11"/><name val="Calibri"/></font></fonts><fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF24486E"/><bgColor indexed="64"/></patternFill></fill></fills><borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="3"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/><xf numFmtId="49" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/><xf numFmtId="49" fontId="1" fillId="2" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1"/></cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'
        z.writestr('xl/styles.xml',style)
        for path,node in [('[Content_Types].xml',ct),('_rels/.rels',rels),('xl/workbook.xml',wb),('xl/_rels/workbook.xml.rels',wr)]:z.writestr(path,xml(node))
    raw=b.getvalue()
    if len(raw)>MAX_BYTES:raise InvalidMatrix('XLSX too large')
    # The generated archive must satisfy the same expanded size constraints.
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum(x.file_size for x in z.infolist())>LIMIT:raise InvalidMatrix('expanded XLSX too large')
        for member in z.namelist():parse(z,member)
    return raw

def parse(z,path):
    raw=z.read(path)
    # Restrict XML to UTF-8, disallow declarations/entities and alternate encodings.
    s=raw.decode('utf-8-sig')
    if re.search(r'<!\s*(DOCTYPE|ENTITY)',s,re.I) or '\x00' in s:raise InvalidMatrix('unsafe XLSX XML')
    # Feed incrementally and check depth/node count before materializing the full tree.
    parser=ET.XMLPullParser(events=('start','end')); depth=0; count=0; root=None
    for pos in range(0,len(s),8192):
        parser.feed(s[pos:pos+8192])
        for event,element in parser.read_events():
            if event=='start':
                if root is None:root=element
                depth+=1;count+=1
                if depth>MAX_XML_DEPTH or count>MAX_XML_NODES:raise InvalidMatrix('XLSX XML complexity limit exceeded')
            else:depth-=1
    parser.close()
    if root is None:raise InvalidMatrix('empty XLSX XML')
    return root
def txt(node):return ''.join(n.text or '' for n in node.iter(tag(NS,'t')))
def read_rows(z,path,width,strings):
    root=parse(z,path);sd=root.find(tag(NS,'sheetData'))
    if sd is None:raise InvalidMatrix('missing sheet data')
    if any(True for _ in root.iter(tag(NS,'f'))):raise InvalidMatrix('formulas not supported; paste values only')
    out=[];last=0
    for row in sd:
        if row.tag!=tag(NS,'row'):raise InvalidMatrix('unexpected row')
        rn=int(row.attrib['r'])
        if not last<rn<=MAX_ROWS+1:raise InvalidMatrix('invalid or excessive row number')
        last=rn;vals=['']*width;seen=set()
        for c in row:
            if c.tag!=tag(NS,'c'):raise InvalidMatrix('unexpected cell')
            m=re.fullmatch(r'([A-Z]{1,3})([1-9][0-9]*)',c.attrib['r']);
            if not m or int(m[2])!=rn:raise InvalidMatrix('invalid cell address')
            ci=0
            for k in m[1]:ci=ci*26+ord(k)-64
            if ci in seen:raise InvalidMatrix('duplicate cell')
            seen.add(ci);typ=c.get('t','n');v=c.findtext(tag(NS,'v')) or ''
            if typ=='inlineStr':v=txt(c)
            elif typ=='s':
                idx=int(v)
                if not 0<=idx<len(strings):raise InvalidMatrix('bad shared string index')
                v=strings[idx]
            elif typ=='b':
                if v not in ('0','1'):raise InvalidMatrix('bad boolean cell')
                v='true' if v=='1' else 'false'
            elif typ not in ('n','str'):raise InvalidMatrix('unsupported cell type; use text/number/boolean')
            if ci>width:
                if v:raise InvalidMatrix('unexpected extra column')
                continue
            if len(v)>32767:raise InvalidMatrix('XLSX cell exceeds character limit')
            vals[ci-1]=v
        if rn==1 or any(vals):out.append((rn,vals))
    return out

def decode_row(t,cells):
    r=dict(zip(HEADERS[t],cells));complex_fields={'single_value_predicates','required_parts','covers','evidence_ids','extra_qualifiers'}
    for k in list(r):
        if k in complex_fields:r[k]=loads(r[k]) if r[k] else ({} if k=='extra_qualifiers' else [])
        elif k in TYPED|{'schema_version'} and k!='value':r[k]=loads(r[k].lower() if k in {'available','reviewed','scope_match','jointly_sufficient','disclosable'} else r[k])
    if t=='claims':
        typ=r.pop('value_type');v=r['value']
        if typ=='text':pass
        elif typ=='integer':
            if not re.fullmatch(r'-?\d+',v):raise InvalidMatrix('integer value required')
            r['value']=int(v)
        elif typ=='number':r['value']=float(v)
        elif typ=='boolean':
            if v.lower() not in ('true','false'):raise InvalidMatrix('boolean value required')
            r['value']=v.lower()=='true'
        else:raise InvalidMatrix('value_type must be text/integer/number/boolean')
        extra=r.pop('extra_qualifiers')
        if type(extra) is not dict or set(BASE)&extra.keys():raise InvalidMatrix('extra_qualifiers must be object without base fields')
        r['qualifiers']={**{k:r.pop(k) for k in BASE},**extra}
    return r

def import_xlsx(raw):
    if len(raw)>MAX_BYTES:raise InvalidMatrix('XLSX too large')
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist();names=[x.filename for x in infos]
            if len(infos)>100 or len(names)!=len(set(names)) or sum(x.file_size for x in infos)>LIMIT:raise InvalidMatrix('unsafe XLSX archive size or duplicate parts')
            if any(x.flag_bits&1 or x.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) or 'vba' in x.filename.lower() or 'externallinks' in x.filename.lower() for x in infos):raise InvalidMatrix('encrypted, macro or external-link XLSX unsupported')
            for part in names:
                if part.endswith('.rels') and any(r.get('TargetMode','').lower()=='external' for r in parse(z,part)):
                    raise InvalidMatrix('external relationship unsupported')
            wb=parse(z,'xl/workbook.xml');rels=parse(z,'xl/_rels/workbook.xml.rels');lookup={}
            for rel in rels:
                if rel.get('TargetMode')=='External':raise InvalidMatrix('external relationship unsupported')
                rid=rel.attrib['Id']
                if rid in lookup:raise InvalidMatrix('duplicate relationship')
                target=rel.attrib['Target'];p=target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/'+target)
                lookup[rid]=(rel.attrib['Type'],p)
            s=wb.find(tag(NS,'sheets'));mapping={};strings=[]
            if 'xl/sharedStrings.xml' in names:strings=[txt(n) for n in parse(z,'xl/sharedStrings.xml').findall(tag(NS,'si'))]
            for sh in s:
                name=sh.attrib['name'];typ,path=lookup[sh.attrib[tag(REL,'id')]]
                if name in mapping or typ!=REL+'/worksheet' or not re.fullmatch(r'xl/worksheets/[^/]+\.xml',path) or path in mapping.values():raise InvalidMatrix('invalid sheet relationship')
                mapping[name]=path
            if set(mapping)!=set(SHEETS):raise InvalidMatrix('expected meta and six named data sheets')
            data={}
            for t in SHEETS:
                rr=read_rows(z,mapping[t],len(HEADERS[t]),strings)
                if not rr or rr[0]!=(1,HEADERS[t]):raise InvalidMatrix(f'{t}: incorrect header')
                records=[]
                for n,c in rr[1:]:
                    try:records.append(decode_row(t,c))
                    except (ValueError,TypeError,KeyError) as e:raise InvalidMatrix(f'{t} row {n}: {e}') from e
                if t=='meta':
                    if len(records)!=1:raise InvalidMatrix('meta must contain one row')
                    data.update(records[0])
                else:data[t]=records
            if len(j(data).encode('utf-8'))>MAX_BYTES:raise InvalidMatrix('snapshot too large')
            return Matrix(data).data
    except (zipfile.BadZipFile,ET.ParseError,UnicodeError,KeyError,ValueError,TypeError,AttributeError,IndexError,RuntimeError,OSError,RecursionError) as e:raise InvalidMatrix(f'XLSX: {e}') from e
