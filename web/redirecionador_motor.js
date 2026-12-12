// (12/11, Douglas) CIS – Redirecionador: o MOTOR que roda no site gerado.
// Escrito em JavaScript antigo (ES5) de propósito: o mesmo código é usado no simulador do CIS e é copiado
// (via .toString) para dentro do index.html gerado, para funcionar até em celular velho.
// cisColetar()          -> lê o aparelho de verdade (navegador, tela, idioma, hora, origem, parâmetros)
// cisDetectar(E)        -> traduz isso em aparelho / sistema / dispositivo / navegador / idioma / região / robô
// cisEscolher(CFG,E,al) -> diz qual caminho serve e para qual link mandar
var CIS_REDIR = (function () {

function cisColetar() {
  var n = window.navigator || {}, s = window.screen || {}, fuso = '', d = new Date();
  try { fuso = Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) {}
  var idi = (n.languages && n.languages.length) ? n.languages : [n.language || n.userLanguage || ''];
  var lista = []; for (var i = 0; i < idi.length; i++) lista.push(String(idi[i] || ''));
  return { ua: n.userAgent || '', toques: n.maxTouchPoints || 0, idiomas: lista,
    largura: s.width || window.innerWidth || 0, fuso: fuso, hora: d.getHours(), dia: d.getDay(),
    origem: document.referrer || '', busca: location.search || '' };
}

function cisDetectar(E) {
  var l = String(E.ua || '').toLowerCase(), r = {};
  var iphone = /iphone|ipod/.test(l);
  var ipad = /ipad/.test(l) || (/macintosh/.test(l) && (E.toques || 0) > 1);   // iPad novo finge ser Mac
  var android = /android/.test(l);
  r.sistema = iphone ? 'ios' : ipad ? 'ipados' : android ? 'android' : /cros/.test(l) ? 'chromeos' :
    /windows/.test(l) ? 'windows' : /mac os x|macintosh/.test(l) ? 'macos' : /linux|x11/.test(l) ? 'linux' : 'outro';
  var tablet = ipad || (android && !/mobile/.test(l)) || /tablet|kindle|silk|playbook/.test(l);
  var celular = !tablet && (iphone || android || /mobile|iemobile|opera mini|blackberry|windows phone/.test(l));
  r.dispositivo = tablet ? 'tablet' : celular ? 'celular' : 'computador';
  r.aparelho = iphone ? 'iphone' : ipad ? 'ipad' : android ? (tablet ? 'android_tablet' : 'android_celular') :
    r.sistema === 'windows' ? 'pc_windows' : r.sistema === 'macos' ? 'mac' : r.sistema === 'chromeos' ? 'chromebook' :
    r.sistema === 'linux' ? 'pc_linux' : 'outro';
  r.navegador = /instagram/.test(l) ? 'instagram' : /fban|fbav|fb_iab|fbios|fb4a/.test(l) ? 'facebook' :
    /musical_ly|tiktok|bytedance/.test(l) ? 'tiktok' : /edg(e|a|ios)?\//.test(l) ? 'edge' : /opr\/|opera|opios/.test(l) ? 'opera' :
    /samsungbrowser/.test(l) ? 'samsung' : /firefox|fxios/.test(l) ? 'firefox' : /chrome|crios|crmo|chromium/.test(l) ? 'chrome' :
    /safari/.test(l) ? 'safari' : 'outro';
  r.robo = /bot|crawl|spider|slurp|facebookexternalhit|whatsapp|telegram|preview|headless|lighthouse/.test(l);
  var idi = String((E.idiomas && E.idiomas[0]) || '').toLowerCase().replace('_', '-');
  r.idioma = idi;
  var reg = ''; for (var i = 0; i < (E.idiomas || []).length && !reg; i++) {
    var p = String(E.idiomas[i]).replace('_', '-').split('-'); if (p.length > 1 && p[p.length - 1].length === 2) reg = p[p.length - 1].toUpperCase(); }
  r.regiao = reg;
  return r;
}

function cisParam(busca, nome) {
  var q = String(busca || '').replace(/^\?/, '').split('&');
  for (var i = 0; i < q.length; i++) { var kv = q[i].split('='); var k = kv[0];
    try { k = decodeURIComponent(k.replace(/\+/g, ' ')); } catch (e) {}
    if (k === nome) { var v = kv.slice(1).join('='); try { v = decodeURIComponent(v.replace(/\+/g, ' ')); } catch (e) {} return v; } }
  return null;
}

function cisCond(c, D, E) {
  var v = c.valores || [], ok = false, i, t;
  switch (c.campo) {
    case 'aparelho': case 'sistema': case 'dispositivo': case 'navegador':
      ok = v.indexOf(D[c.campo]) >= 0; break;
    case 'idioma':
      for (i = 0; i < v.length; i++) { t = String(v[i]).toLowerCase(); if (D.idioma === t || D.idioma.indexOf(t + '-') === 0) ok = true; } break;
    case 'regiao':
      for (i = 0; i < v.length; i++) if (String(v[i]).toUpperCase() === D.regiao) ok = true; break;
    case 'fuso':
      for (i = 0; i < v.length; i++) { t = String(v[i]).toLowerCase(); if (t && String(E.fuso || '').toLowerCase().indexOf(t) === 0) ok = true; } break;
    case 'hora':
      var de = +c.de || 0, ate = (c.ate === '' || c.ate == null) ? 24 : +c.ate, h = E.hora;
      ok = de <= ate ? (h >= de && h < ate) : (h >= de || h < ate); break;
    case 'dia':
      ok = v.indexOf(String(E.dia)) >= 0; break;
    case 'largura':
      ok = (c.min === '' || c.min == null || E.largura >= +c.min) && (c.max === '' || c.max == null || E.largura <= +c.max); break;
    case 'origem':
      for (i = 0; i < v.length; i++) { t = String(v[i]).toLowerCase(); if (t && String(E.origem || '').toLowerCase().indexOf(t) >= 0) ok = true; }
      if (!v.length) ok = !E.origem; break;
    case 'param':
      var val = cisParam(E.busca, c.nome || '');
      ok = val !== null && (!c.valor || String(val).toLowerCase() === String(c.valor).toLowerCase()); break;
    case 'robo':
      ok = D.robo; break;
  }
  return c.op === 'nao' ? !ok : ok;
}

function cisSeguro(u) {
  u = String(u || '').replace(/^\s+|\s+$/g, '');
  return /^(https?:\/\/|mailto:|tel:|sms:|\/|\.\/|\.\.\/|#)/i.test(u) ? u : '';
}

function cisJuntar(url, busca) {
  var q = String(busca || '').replace(/^\?/, '').split('&'), f = [];
  for (var i = 0; i < q.length; i++) if (q[i] && q[i].split('=')[0] !== 'cis_teste') f.push(q[i]);   // o modo teste não vai junto
  busca = f.join('&');
  if (!busca) return url;
  var h = '', k = url.indexOf('#'); if (k >= 0) { h = url.slice(k); url = url.slice(0, k); }
  return url + (url.indexOf('?') >= 0 ? '&' : '?') + busca + h;
}

// devolve {caminho: índice ou -1, nome, url, detectado}
function cisEscolher(CFG, E, sorteio) {
  var D = cisDetectar(E), C = CFG.caminhos || [], i, j;
  for (i = 0; i < C.length; i++) {
    var R = C[i]; if (R.ativo === false) continue;
    var cs = R.conds || [], todas = R.modo !== 'qualquer', ok = todas;
    for (j = 0; j < cs.length; j++) { var r = cisCond(cs[j], D, E); if (todas && !r) { ok = false; break; } if (!todas && r) { ok = true; break; } }
    if (!cs.length) ok = true;
    if (!ok) continue;
    var ds = [], tot = 0;
    for (j = 0; j < (R.destinos || []).length; j++) { var u = cisSeguro(R.destinos[j].url), p = +R.destinos[j].peso; if (!(p >= 0)) p = 1; if (u && p > 0) { ds.push({ url: u, peso: p }); tot += p; } }
    if (!ds.length) continue;
    var x = (sorteio == null ? Math.random() : sorteio) * tot, esc = ds[ds.length - 1].url;
    for (j = 0; j < ds.length; j++) { x -= ds[j].peso; if (x < 0) { esc = ds[j].url; break; } }
    return { caminho: i, nome: R.nome || ('Caminho ' + (i + 1)), url: CFG.repassar ? cisJuntar(esc, E.busca) : esc, detectado: D };
  }
  var pad = cisSeguro(CFG.padrao);
  return { caminho: -1, nome: 'Link padrão', url: pad ? (CFG.repassar ? cisJuntar(pad, E.busca) : pad) : '', detectado: D };
}

return { coletar: cisColetar, detectar: cisDetectar, cond: cisCond, param: cisParam, seguro: cisSeguro, juntar: cisJuntar, escolher: cisEscolher,
  fontes: [cisColetar, cisDetectar, cisParam, cisCond, cisSeguro, cisJuntar, cisEscolher] };
})();
if (typeof module !== 'undefined') module.exports = CIS_REDIR;
