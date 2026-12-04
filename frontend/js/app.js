import {api} from './api.js';
const $ = id => document.getElementById(id);
const form = $('formulario'), modal = $('modal');
let lanchas = [], pagina = 1, editando = null, generacion = 0;
const porPagina = 12;
const el = (tag, text, clase) => { const e = document.createElement(tag); if(text !== undefined) e.textContent = text; if(clase) e.className = clase; return e; };
const normalizar = s => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function fecha(value) { const d = new Date(/Z$|[+-]\d\d:\d\d$/.test(value) ? value : value+'Z'); return d.toLocaleString('es-CL'); }
function fila(dl, titulo, valor) { const row=el('div'); row.append(el('dt',titulo),el('dd',valor || '—')); dl.append(row); }
function tarjeta(l) {
 const card=el('article',undefined,'tarjeta-lancha'), head=el('div',undefined,'tarjeta-header');
 const clase={'En guardería':'estado-en-guarderia','En revisión':'estado-revision','Fuera del puerto':'estado-fuera'}[l.estado];
 head.append(el('h2',l.cliente),el('span',l.estado,`estado ${clase}`)); card.append(head);
 const datos=el('dl',undefined,'datos');
 for(const [k,v] of [['Lancha',l.nombre],['Patente',l.patente],['Ubicación',l.ubicacion],['Condición',l.condicion],['Carro',l.carro+(l.patente_carro?' · '+l.patente_carro:'')]]) fila(datos,k,v);
 card.append(datos);
 const fuel=el('div',undefined,'combustible'); const label=el('label');label.append(el('span','Combustible'),el('span',l.combustible===null?'Sin medir':l.combustible+'%')); fuel.append(label);
 if(l.combustible!==null){const progress=el('progress');progress.max=100;progress.value=l.combustible;progress.setAttribute('aria-label','Combustible');fuel.append(progress);}card.append(fuel);
 if(l.notas) card.append(el('p',l.notas,'notas'));
 const acciones=el('div',undefined,'tarjeta-acciones');const h=el('button','Historial','btn btn-secundario');h.onclick=()=>historial(l);const b=el('button','Ver / editar','btn btn-principal');b.onclick=()=>abrir(l);acciones.append(h,b);card.append(acciones);return card;
}
function render(){
 $('total').textContent=lanchas.length;
 for(const [id,estado] of [['guarderia','En guardería'],['revision','En revisión'],['fuera','Fuera del puerto']]) $(id).textContent=lanchas.filter(l=>l.estado===estado).length;
 const q=normalizar($('buscar').value), f=$('filtro').value;
 const lista=lanchas.filter(l=>(!f||l.estado===f)&&normalizar([l.nombre,l.cliente,l.patente,l.patente_carro,l.ubicacion].join(' ')).includes(q));
 const paginas=Math.max(1,Math.ceil(lista.length/porPagina));pagina=Math.max(1,Math.min(pagina,paginas));
 $('lista').replaceChildren(...lista.slice((pagina-1)*porPagina,pagina*porPagina).map(tarjeta));
 if(!lista.length) $('lista').append(el('div',lanchas.length?'No se encontraron embarcaciones.':'Aún no hay lanchas registradas. Presiona Nueva lancha para comenzar.','vacio'));
 $('mensaje').textContent=`${lista.length} embarcaciones encontradas`;$('pagina').textContent=`Página ${pagina} de ${paginas}`;$('anterior').disabled=pagina===1;$('siguiente').disabled=pagina===paginas;
}
async function cargar(){const g=generacion;try{const datos=await api('/lanchas');if(g!==generacion||$('panel').hidden)return;lanchas=datos;render();}catch(e){if(g===generacion)$('mensaje').textContent='Error al cargar: '+e.message;}}
function carro(){const input=form.elements.patente_carro;const oculto=form.elements.carro.value==='Sin carro';$('campo-carro').hidden=oculto;input.disabled=oculto;if(oculto)input.value='';}
function abrir(l=null){editando=l?.id ?? null;form.reset();$('error').textContent='';$('titulo-modal').textContent=l?'Ficha de embarcación':'Registrar lancha';if(l) for(const [k,v] of Object.entries(l)){if(form.elements.namedItem(k))form.elements.namedItem(k).value=v??'';}carro();modal.showModal();}
async function historial(l){const g=generacion;const d=$('modal-historial'), cont=$('historial-lista');$('historial-titulo').textContent='Historial · '+l.patente;cont.replaceChildren(el('p','Cargando…'));d.showModal();try{const registros=await api(`/lanchas/${l.id}/historial`);if(g!==generacion||!d.open)return;cont.replaceChildren(...registros.map(r=>{const item=el('article',undefined,'historial-item');item.append(el('strong',r.accion+' · '+fecha(r.fecha)));for(const [k,v] of [['Responsable',r.datos.responsable?.nombre ? `${r.datos.responsable.nombre} (${r.datos.responsable.username})` : 'Sin registro de usuario'],['Cliente',r.datos.cliente],['Estado',r.datos.estado],['Condición',r.datos.condicion],['Combustible',r.datos.combustible===null?'Sin medir':r.datos.combustible+'%'],['Inventario',r.datos.inventario],['Observaciones',r.datos.notas]])item.append(el('p',`${k}: ${v||'—'}`));return item;}));}catch(e){cont.replaceChildren(el('p',e.message,'error'));}}
$('nuevo').onclick=()=>abrir();$('cerrar').onclick=$('cancelar').onclick=()=>modal.close();$('cerrar-historial').onclick=()=>$('modal-historial').close();form.elements.carro.onchange=carro;
for(const name of ['patente','patente_carro'])form.elements[name].addEventListener('input',e=>{e.target.value=e.target.value.toUpperCase().replace(/[^A-Z0-9-]/g,'');});
$('buscar').oninput=$('filtro').onchange=()=>{pagina=1;render();};$('anterior').onclick=()=>{pagina--;render();};$('siguiente').onclick=()=>{pagina++;render();};
form.onsubmit=async e=>{e.preventDefault();$('guardar').disabled=true;$('error').textContent='';const datos=Object.fromEntries(new FormData(form));datos.patente_carro??='';datos.combustible=datos.combustible===''?null:Number(datos.combustible);try{await api(editando?`/lanchas/${editando}`:'/lanchas',{method:editando?'PUT':'POST',body:JSON.stringify(datos)});modal.close();await cargar();}catch(e){$('error').textContent=e.message;}finally{$('guardar').disabled=false;}};

function mostrarAcceso(mensaje='') {
  generacion++; $('nombre-usuario').textContent=''; $('historial-titulo').textContent='Historial';
  for (const id of ['modal','modal-historial']) if ($(id).open) $(id).close();
  form.reset(); $('historial-lista').replaceChildren();
  lanchas=[]; pagina=1; render(); $('panel').hidden=true; $('cuenta').hidden=true;
  $('acceso').hidden=false; $('verificando').hidden=true; $('login').hidden=false;
  $('login').reset(); $('error-login').textContent=mensaje;
}
async function mostrarPanel(perfil) {
  generacion++;
  $('acceso').hidden=true; $('panel').hidden=false; $('cuenta').hidden=false;
  $('nombre-usuario').textContent=`${perfil.nombre} · ${perfil.rol==='admin'?'Administrador':'Operario'}`;
  await cargar();
}
$('login').onsubmit=async e=>{
  e.preventDefault(); $('entrar').disabled=true; $('error-login').textContent='';
  try {const perfil=await api('/auth/login',{method:'POST',body:JSON.stringify(Object.fromEntries(new FormData(e.target)))});e.target.reset();await mostrarPanel(perfil);}
  catch(err){$('error-login').textContent=err.message;}
  finally{$('entrar').disabled=false;}
};
$('salir').onclick=async()=>{
  $('salir').disabled=true;
  try{await api('/auth/logout',{method:'POST'});mostrarAcceso();}
  catch(e){$('mensaje').textContent='No se pudo cerrar la sesión: '+e.message;}
  finally{$('salir').disabled=false;}
};
window.addEventListener('sesion-vencida',()=>mostrarAcceso('Tu sesión terminó. Ingresa nuevamente.'));
(async()=>{try{await mostrarPanel(await api('/auth/me'));}catch(e){mostrarAcceso();}})();
