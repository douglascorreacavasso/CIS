"""Actual MEDIR JS + elementos_medidos + renderer assignment AST; authored fixture, no browser."""
import ast,json,pathlib,subprocess,sys,hashlib,html
from html.parser import HTMLParser
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import importar_site,interface_modern
from interface_modern import tipo_input
# Explicit authored mock DOM: actual MEDIR executes; no external site or browser.
MOCK=r'''
const attrs=(v)=>({getAttribute(n){return this.attrs[n]??null},attrs:v});
function el(tag,a={}){return Object.assign(attrs(a),{tagName:tag.toUpperCase(),getBoundingClientRect(){return {left:20,top:this.y||20,width:180,height:40}},closest(){return null},matches(s){return s===':disabled'&&!!this.disabled},innerText:'',textContent:'',placeholder:a.placeholder||'',labels:[],value:'PRIVATE_TYPED_OR_PREFILLED',required:false,readOnly:false,multiple:false,disabled:false,id:a.id||'',options:[]})}
const label=(s)=>({innerText:s,textContent:s});
function opt(txt,value,disabled=false,hidden=false){return Object.assign(attrs({value}),{label:txt,textContent:txt,disabled,hidden,selected:true,parentElement:{tagName:'SELECT',disabled:false}})}
let b=el('div',{role:'button'});b.innerText='Avançar';b.y=20;
let inp=el('input',{type:'text',placeholder:'Nome'});inp.y=70;
let mail=el('input',{type:'email','aria-label':'E-mail'});mail.y=120;mail.required=true;
let ro=el('input',{type:'text','aria-label':'Referência'});ro.y=170;ro.readOnly=true;
let sel=el('select',{});sel.y=220;sel.labels=[label('Categoria')];sel.required=true;sel.options=[opt('Papel','PRIVATE_OPTION_ID1'),opt('<img src=x onerror=alert(1)>','PRIVATE_OPTION_ID2'),opt('Indisponível','PRIVATE_OPTION_ID3',true),opt('HIDDEN_PRIVATE','PRIVATE_HIDDEN',false,true)];
let multi=el('select',{'aria-label':'Seleções'});multi.y=270;multi.multiple=true;multi.disabled=true;multi.options=[opt('A','PRIVATE_MULTI')];
let ta=el('textarea',{'aria-labelledby':'lg',placeholder:'Sua mensagem'});ta.y=320;ta.textContent='PRIVATE_TEXTAREA_DEFAULT';ta.required=true;ta.readOnly=true;
let form=el('form',{action:'https://invalid.example/PRIVATE_ACTION'});form.y=370;
const es=[b,inp,mail,ro,sel,multi,ta,form];let captured=null;
global.document={querySelectorAll(){return es},getElementById(id){if(id==='lg')return label('Mensagem');return null},documentElement:{scrollHeight:420},body:{scrollHeight:420,appendChild(o){captured=o.textContent}},title:'fixture',readyState:'complete',createElement(){return {}}};
global.getComputedStyle=()=>({display:'block',visibility:'visible',opacity:'1',fontFamily:'Arial',fontSize:'14px'});
global.scrollX=0;global.scrollY=0;global.innerWidth=480;global.innerHeight=500;global.scrollTo=()=>{};global.setTimeout=f=>f();
'''
def measurement():
    js=importar_site.MEDIR.removeprefix('<script>').removesuffix('</script>')
    cp=subprocess.run(['node','-e',MOCK+'\n'+js+'\nconsole.log(captured);'],capture_output=True,text=True,check=True)
    return json.loads(cp.stdout)
def assignment_fragments():
    tree=ast.parse((ROOT/'gerador.py').read_text())
    # Exact assignments from source's two campo paths, not a rewritten renderer.
    found={}
    for n in ast.walk(tree):
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='inner' for t in n.targets):
            src=ast.get_source_segment((ROOT/'gerador.py').read_text(),n) or ''
            if 'campo-css' in src:found['recriado']=n
            if 'campo-sobre' in src and 'src=' in src:found['fiel']=n
    assert set(found)=={'recriado','fiel'},found
    return found
def render(el,mode,frags):
    env={'el':el,'op':{'base':'bootstrap'},'st':'color:red','arq':'assets/campo.png','fs':1.2,'rgb':lambda _: '#14141e','esc':lambda s:html.escape(s or '',quote=True),'tipo_input':tipo_input}
    try:from campos_dom import render_campo;env['render_campo']=render_campo
    except ImportError:pass
    exec(compile(ast.fix_missing_locations(ast.Module(body=[frags[mode]],type_ignores=[])),'gerador.py','exec'),env)
    return env['inner']
class Parse(HTMLParser):
    def __init__(self):super().__init__();self.tags=[];self.text=[]
    def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))
    def handle_data(self,data):self.text.append(data)
def parse(s):
    p=Parse();p.feed(s);return p
def test():
    m=measurement();assert m['W']==480
    els=importar_site.elementos_medidos(m);assert len(els)==8
    frags=assignment_fragments()
    outputs={mode:{e['texto']:render(e,mode,frags) for e in els if e['tipo']=='campo'} for mode in frags}
    # Role button fixed prior: record unchanged result separately.
    role_ok=any(x['tipo']=='botao' and x['texto']=='Avançar' for x in els)
    checks={}
    for mode,d in outputs.items():
        def control(name):
            p=parse(d[name]);return p,next((x for x in p.tags if x[0] in ('input','select','textarea')),None)
        # Identify textarea by old or corrected label.
        taname='Mensagem' if 'Mensagem' in d else 'Sua mensagem'
        s,st=control('Categoria');ta,tt=control(taname);mu,mt=control('Seleções');ema,et=control('E-mail');ro,rt=control('Referência');norm,nt=control('Nome')
        checks[mode]={
          'native_select':st[0]=='select','native_textarea':tt[0]=='textarea',
          'select_label':st[1].get('aria-label')=='Categoria','textarea_label':tt[1].get('aria-label')=='Mensagem',
          'select_required':'required' in st[1],'textarea_required':'required' in tt[1],
          'textarea_readonly':'readonly' in tt[1],'input_readonly':'readonly' in rt[1],
          'email_native_required':et[0]=='input' and et[1].get('type')=='email' and 'required' in et[1],
          'multiple_disabled':mt[0]=='select' and 'multiple' in mt[1] and 'disabled' in mt[1],
          'option_labels': 'Papel' in s.text and '<img src=x onerror=alert(1)>' in s.text and 'Indisponível' in s.text,
          'disabled_option':any(t=='option' and 'disabled' in a and a.get('value')=='cis-option-3' for t,a in s.tags),
          'xss_escaped':not any(t=='img' and 'onerror' in a for t,a in s.tags),
          'normal_text':nt[0]=='input' and nt[1].get('type')=='text' and nt[1].get('aria-label')=='Nome',
          'no_user_values':all('PRIVATE_' not in h and 'HIDDEN_PRIVATE' not in h for h in d.values()),
          'no_remote_action':all('action=' not in h and 'invalid.example' not in h for h in d.values())}
    plain={'tipo':'campo','texto':'Nome','do_site':False}
    blank={mode:render(plain,mode,frags) for mode in frags}
    return {'scope':'actual JS mock/actual Python conversion and exact HTML assignment AST; no full browser or image renderer','role_button_preserved':role_ok,'checks':checks,'ordinary_non_dom_outputs':blank,'fixture_outputs':outputs,'measurement_no_private': all('PRIVATE_' not in json.dumps(x) for x in m['itens'] if x.get('tag') in ('input','select','textarea'))}
if __name__=='__main__':
    r=test();print(json.dumps(r,ensure_ascii=False,indent=2))
