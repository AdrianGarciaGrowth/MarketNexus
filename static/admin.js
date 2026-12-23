const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
let leads=[],content=[],current=null,editingContent=null,config={};
const labels={forex:"Forex",stocks:"Bolsa de Valores",investments:"Inversiones",options:"Opciones",automation:"Automatización",technical:"Análisis técnico",brand:"Marca personal",business:"Marketing multinivel"};
const stages={new:"Nuevo",engaged:"Activo",requested:"Solicitó información",closed:"Cerrado",archived:"Archivado"};
const names=new Intl.DisplayNames(["es"],{type:"region",fallback:"code"});
function el(tag,text,cls){let n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n}
async function api(path,data){let r=await fetch(path,data===undefined?{}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});let obj=await r.json();if(!r.ok)throw Error(obj.error||"Error");return obj}
function error(e){$("#error").textContent=e.message||String(e)}
function login(){ $("#app").classList.add("hide");$("#login").classList.remove("hide")}
async function show(){ $("#login").classList.add("hide");$("#app").classList.remove("hide");try{config=await api("/api/config");$("#configText").textContent="Registro: "+(config.live?"activo":"desactivado")+" · Correo: "+(config.email?"activo":"desactivado")+" · Contacto: "+config.contact;await refresh();await refreshContent();await refreshEmail()}catch(e){error(e)}}
$("#loginForm").onsubmit=async e=>{e.preventDefault();try{await api("/api/admin/login",{password:new FormData(e.target).get("password")});e.target.reset();show()}catch(e){$("#loginMsg").textContent=e.message}};
$("#logout").onclick=async()=>{try{await api("/api/admin/logout",{});location.reload()}catch(e){error(e)}};
api("/api/admin/session").then(r=>r.authenticated?show():login()).catch(login);
$$("[data-page]").forEach(b=>b.onclick=()=>{$$("[data-page]").forEach(x=>x.classList.toggle("active",x===b));$$("[data-view]").forEach(x=>x.classList.toggle("hide",x.dataset.view!==b.dataset.page));$("#heading").textContent=b.textContent.trim().replace(/^[^\p{L}]+/u,"");$("#error").textContent=""});
function topicList(l){try{return JSON.parse(l.topics).map(t=>labels[t]||t)}catch{return []}}
function chart(id,vals){let target=$(id);target.replaceChildren();let arr=Object.entries(vals).sort((a,b)=>b[1]-a[1]).slice(0,7);if(!arr.length){target.append(el("p","Aún no hay datos."));return};let max=arr[0][1];for(let [k,v] of arr){let row=el("div",undefined,"chart-row"),track=el("div",undefined,"track"),bar=el("i",undefined,"w"+Math.round(v/max*20)*5);track.append(bar);row.append(el("span",k),track,el("span",v));target.append(row)}}
function count(arr){return arr.reduce((a,k)=>(a[k]=(a[k]||0)+1,a),Object.create(null))}
async function refresh(){leads=(await api("/api/admin/leads")).leads;$("#total").textContent=leads.length;$("#qualified").textContent=leads.filter(l=>l.score>=60).length;$("#countries").textContent=new Set(leads.map(l=>l.country)).size;$("#optins").textContent=leads.filter(l=>l.email_optin&&l.confirmed).length;chart("#sources",count(leads.map(l=>l.source)));chart("#topicsChart",count(leads.flatMap(topicList)));chart("#countriesChart",count(leads.map(l=>names.of(l.country)||l.country)));const select=$("#countryFilter"),old=select.value;select.replaceChildren(new Option("Todos los países",""));[...new Set(leads.map(l=>l.country))].sort().forEach(c=>select.add(new Option(names.of(c)||c,c)));select.value=old;renderLeads()}
function renderLeads(){let q=$("#search").value.toLowerCase(),st=$("#stageFilter").value,c=$("#countryFilter").value;let data=leads.filter(l=>[l.name,l.email,l.country,names.of(l.country)].join(" ").toLowerCase().includes(q)&&(!st||l.stage===st)&&(!c||l.country===c));let tbody=$("#leadRows");tbody.replaceChildren();if(!data.length){let tr=el("tr"),td=el("td","No hay prospectos para mostrar.");td.colSpan=8;tr.append(td);tbody.append(tr);return}for(let l of data){let tr=el("tr"),person=el("td");person.append(el("strong",l.name),el("span",l.email,"sub"));let topic=topicList(l).join(", "),score=el("td"),action=el("td"),b=el("button","Ver","small secondary");score.append(el("span",l.score+" pts","pill"));b.onclick=()=>edit(l);action.append(b);tr.append(person,el("td",names.of(l.country)||l.country),el("td",topic),el("td",l.source),score,el("td",l.email_optin?(l.confirmed?"Confirmado":"Pendiente"):"Sin suscripción"),el("td",stages[l.stage]),action);tbody.append(tr)}}
["#search","#stageFilter","#countryFilter"].forEach(s=>$(s).oninput=renderLeads);
function edit(l){current=l;$("#editName").textContent=l.name;$("#editDetails").textContent=l.email+" · "+(names.of(l.country)||l.country)+" · "+topicList(l).join(", ");$("#editForm").elements.stage.value=l.stage;$("#editForm").elements.notes.value=l.notes;$("#edit").classList.remove("hide")}
$("#closeEdit").onclick=()=>$("#edit").classList.add("hide");$("#editForm").onsubmit=async e=>{e.preventDefault();try{await api("/api/admin/lead",{id:current.id,stage:e.target.elements.stage.value,notes:e.target.elements.notes.value});$("#edit").classList.add("hide");refresh()}catch(e){error(e)}};
$("#deleteLead").onclick=async()=>{if(!current||!confirm("¿Eliminar permanentemente los datos de este registro y bloquear sus correos futuros?"))return;try{await api("/api/admin/delete",{id:current.id});$("#edit").classList.add("hide");refresh()}catch(e){error(e)}};
function campaign(){let u=new URL($("#utmLang").value==="es"?"/masterclass":"/",location.origin);u.searchParams.set("utm_source",$("#utmSource").value);u.searchParams.set("utm_campaign",$("#utmCampaign").value||"educacion");u.searchParams.set("lang",$("#utmLang").value);$("#campaignUrl").textContent=u.href;return u.href}
["#utmSource","#utmCampaign","#utmLang"].forEach(s=>$(s).oninput=campaign);campaign();$("#copyLink").onclick=async()=>{try{await navigator.clipboard.writeText(campaign());$("#copyLink").textContent="Copiado"}catch{error(new Error("Copia el enlace visible manualmente."))}};
function radar(){let q=[ $("#radTopic").value,$("#radQuery").value,$("#radCountry").value].filter(Boolean).join(" "),enc=encodeURIComponent(q),lang=$("#radLang").value;let links=[["Reddit","https://www.reddit.com/search/?q="+enc],["YouTube","https://www.youtube.com/results?search_query="+enc],["Google","https://www.google.com/search?q="+enc+"&hl="+lang],["Google Trends","https://trends.google.com/trends/explore?q="+enc+"&hl="+lang],["LinkedIn","https://www.linkedin.com/search/results/content/?keywords="+enc],["TikTok","https://www.tiktok.com/search?q="+enc]];$("#radLinks").replaceChildren(...links.map(([title,href])=>{let a=el("a",title+" ↗","card");a.href=href;a.target="_blank";a.rel="noopener noreferrer";return a}))}$("#radGenerate").onclick=radar;radar();
const topicMap={"Gestión del riesgo":["Risk management","Gestão de risco"],"Forex":["Forex","Forex"],"Acciones":["Stocks","Ações"],"Opciones":["Options","Opções"],"Trading automatizado":["Automated trading","Trading automatizado"],"Marca personal":["Personal branding","Marca pessoal"],"Marketing multinivel":["Network marketing","Marketing multinível"]};
const guide={es:["Antes de estudiar","Tres preguntas para investigar","¿Cómo funciona? ¿Cuáles son sus riesgos y costos? ¿Qué información verificable existe?","Empieza por conceptos y fuentes verificables. Usa simulaciones cuando corresponda. Explora recursos educativos gratuitos en MarketNexus."],en:["Before studying","Three questions to investigate","How does it work? What are the risks and costs? What verifiable information exists?","Start with concepts and verifiable sources. Use simulations when appropriate. Explore free educational resources at MarketNexus."],pt:["Antes de estudar","Três perguntas para investigar","Como funciona? Quais são os riscos e custos? Que informações verificáveis existem?","Comece por conceitos e fontes verificáveis. Use simulações quando apropriado. Explore recursos educativos gratuitos na MarketNexus."]};
const f=$("#contentForm");f.elements.date.value=new Date().toISOString().slice(0,10);
$("#generate").onclick=()=>{let language=f.elements.lang.value,topic=$("#contentTopic").value;if(language!=="es")topic=topicMap[topic][language==="en"?0:1];let g=guide[language];f.elements.title.value=g[1]+": "+topic;f.elements.body.value=g[0]+" "+topic+":\n\n"+g[2]+"\n\n"+g[3]+"\n\n"+campaign()};
function resetContent(){editingContent=null;f.elements.channel.disabled=false;f.reset();f.elements.date.value=new Date().toISOString().slice(0,10);$("#cancelEdit").classList.add("hide")}
$("#cancelEdit").onclick=resetContent;f.onsubmit=async e=>{e.preventDefault();try{let d=Object.fromEntries(new FormData(f));d.channel=f.elements.channel.value;if(editingContent)d.id=editingContent;await api("/api/admin/content",d);resetContent();refreshContent()}catch(e){error(e)}};
const planLabels={draft:'Borrador',scheduled:'Planificado',published:'Publicado'};
const firstDay=$('#firstDay');
firstDay.value=new Date(Date.now()-5*3600000).toISOString().slice(0,10);
$('#campaignPlan').onsubmit=async e=>{
 e.preventDefault();
 const channels=new FormData(e.target).getAll('net');
 if(!channels.length){$('#planResult').textContent='Elige una red.';return}
 try{
  const {added}=await api('/api/admin/campaign',{start:firstDay.value,channels});
  $('#planResult').textContent='Nuevos borradores: '+added+'. Se conservaron los anteriores.';
  await refreshContent();
 }catch(err){error(err)}
};
function visiblePlan(){
 return content.filter(x=>(!$('#network').value||x.channel===$('#network').value)&&(!$('#progressFilter').value||x.status===$('#progressFilter').value));
}
function linkPlan(x,profile=false){
 return location.origin+'/masterclass?utm_source='+x.channel.toLowerCase()+'&utm_campaign=bolsa_'+(profile?'perfil':String(x.day).padStart(2,'0'));
}
function filePlan(x){return x.day?String(x.day).padStart(2,'0')+'.mp4':''}
function copyPlan(label,value){
 const btn=el('button',label,'secondary small');
 btn.onclick=async()=>{
  try{await navigator.clipboard.writeText(value);btn.textContent='Copiado';setTimeout(()=>btn.textContent=label,1800)}
  catch{window.prompt('Copia el contenido',value)}
 };
 return btn;
}
$('#planCsv').onclick=()=>{
 const rows=[['Fecha','Red','Estado','Vídeo','Título','Texto','Enlace directo','Perfil'],...visiblePlan().map(x=>[x.date,x.channel,planLabels[x.status],filePlan(x),x.title,x.body,x.day?linkPlan(x):'',x.day?linkPlan(x,true):''])];
 const quote=v=>'"'+String(v).replace(/^(?=\s*[=+@-])/,"'").replaceAll('"','""')+'"';
 const url=URL.createObjectURL(new Blob(['\uFEFF'+rows.map(row=>row.map(quote).join(';')).join('\r\n')],{type:'text/csv;charset=utf-8'}));
 const a=el('a');a.href=url;a.download='MarketNexus-calendario.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),3000);
};
$('#network').onchange=$('#progressFilter').onchange=renderPlan;
async function refreshContent(){content=(await api("/api/admin/content")).items;renderPlan()}
function renderPlan(){
 const list=$('#contentList'),rows=visiblePlan();
 list.replaceChildren();
 $('#summaryPlan').textContent=rows.length+' de '+content.length+' publicaciones · '+rows.filter(x=>x.status==='published').length+' marcadas como publicadas';
 if(!rows.length) list.append(el('p','Sin publicaciones para esta selección.'));
 rows.forEach(x=>{
  const c=el('div',undefined,'card content-item'),head=el('div',undefined,'row-between'),b=el('button','Editar','secondary small');
  b.onclick=()=>{editingContent=x.id;['title','channel','lang','body','date','status'].forEach(k=>f.elements[k].value=x[k]);f.elements.channel.disabled=!!x.day;$('#cancelEdit').classList.remove('hide');f.scrollIntoView({behavior:'smooth'})};
  head.append(el('strong',x.title),b);
  const actions=el('div',undefined,'toolbar');
  actions.append(copyPlan('Copiar texto',x.body));
  if(x.day)actions.append(copyPlan('Enlace del día',linkPlan(x)),copyPlan('Enlace de perfil',linkPlan(x,true)));
  c.append(head,el('small',[x.date,x.channel,planLabels[x.status],filePlan(x)].filter(Boolean).join(' · ')),el('p',x.body),actions);
  list.append(c);
 });
}
async function refreshEmail(){let result=await api("/api/admin/outbox");if(result.google)$("#configText").textContent="Masterclass y avisos de Google · "+(result.ready?"Servicio disponible":"Revisar conexión o cuota")+" · "+config.contact;$("#mailStatus").textContent=result.google?(result.ready?"Google Apps Script conectado. Los avisos de la clase se procesan automáticamente.":"Sin señal reciente de Google o cuota agotada."):result.enabled?"Proveedor configurado: procesa confirmaciones y secuencias educativas.":"Correo desactivado: configura SMTP y URL HTTPS. No se enviarán mensajes.";let body=$("#mailRows");body.replaceChildren();for(let x of result.items){let tr=el("tr");[x.email,x.kind,x.due,x.state].forEach(v=>tr.append(el("td",v)));body.append(tr)}if(!result.items.length){let tr=el("tr"),td=el("td","No hay mensajes en cola.");td.colSpan=4;tr.append(td);body.append(tr)}}
$("#refreshEmail").onclick=()=>refreshEmail().catch(error);$("#runEmail").onclick=async()=>{try{let r=await api("/api/admin/run-email",{});$("#error").textContent=r.enabled?"Mensajes procesados: "+r.sent:"El correo está desactivado.";refreshEmail()}catch(e){error(e)}};

const scheduleForm=$('#schedule');
async function eventList(){
 const {rows,event}=await api('/api/admin/event');
 if(event){
 scheduleForm.elements.starts.value=new Date(Date.parse(event.starts)-18000000).toISOString().slice(0,16);
 scheduleForm.elements.room.value=event.room;
 }
 $('#waReply').value='';
 $('#waInfo').textContent='';
 const states={waiting:'Sin mensaje',requested:'Solicitó acceso',sent:'Enlace enviado'};
 function draw(){
  const q=$('#waSearch').value.trim().toLowerCase(),filter=$('#waFilter').value;
  const visible=rows.filter(r=>(!filter||filter===r.wa)&&[r.name,r.ref,r.email].some(v=>v.toLowerCase().includes(q)));
  $('#eventCount').textContent=visible.length+' de '+rows.length+' registros · '+rows.filter(r=>r.verified).length+' confirmados · '+rows.filter(r=>r.wa==='requested').length+' solicitudes pendientes · '+rows.filter(r=>r.wa==='sent').length+' enviados';
  $('#eventRows').replaceChildren(...visible.map(r=>{
   const tr=el('tr'),cell=el('td'),select=el('select'),reply=el('td');
   [r.ref,r.name,r.email,r.verified?'Confirmado':'Pendiente'].forEach(v=>tr.append(el('td',v)));
   select.setAttribute('aria-label','WhatsApp de '+r.name);
   for(const [key,label] of Object.entries(states)){
    const opt=new Option(label,key);
    opt.disabled=key==='sent'&&(!event?.room||!r.verified);
    select.add(opt);
   }
   select.value=r.wa;
   select.onchange=async()=>{
    select.disabled=true;
    try{
     await api('/api/admin/whatsapp',{id:r.id,stage:select.value,room:event?.room,starts:event?.starts});
     r.wa=select.value;r.wa_updated=new Date().toISOString();draw();
    }catch(e){select.value=r.wa;error(e)}finally{select.disabled=false}
   };
   cell.append(select);
   if(r.wa_updated)cell.append(el('small',new Date(r.wa_updated).toLocaleString('es-CO')));
   const ready=r.verified&&event?.room&&Date.parse(event.starts)>Date.now();
   const btn=el('button',ready?'Copiar acceso':!r.verified?'Copiar ayuda':'Copiar aviso','secondary small');
   btn.onclick=async()=>{
    const date=event?new Date(event.starts).toLocaleString('es-CO',{dateStyle:'long',timeStyle:'short',timeZone:'America/Bogota'})+' (hora de Bogotá, UTC−5)':'';
    const text='Hola, '+r.name.split(/\s+/)[0]+'. '+(!r.verified?'Para confirmar tu asistencia a la masterclass de MarketNexus, abre el correo de confirmación y pulsa Confirmar. Si no lo encuentras, revisa Spam y Promociones.':!event?'Gracias por escribir a MarketNexus. Tu inscripción está confirmada. Te enviaremos el enlace por este chat cuando tengamos la fecha.':Date.parse(event.starts)<=Date.now()?'La hora de inicio de la masterclass ya pasó. Vamos a revisar la disponibilidad.':'La masterclass de MarketNexus «Bolsa de Valores desde cero» será el '+date+'. '+(ready?'Entra a la clase desde este enlace privado '+event.room:'Te enviaremos el enlace por este chat cuando esté disponible.'));
    $('#waReply').value=text;
    try{await navigator.clipboard.writeText(text);$('#waInfo').textContent='Respuesta copiada. Pégala en el chat de '+r.name+'.'}catch{$('#waReply').select();$('#waInfo').textContent='Copia el texto seleccionado.'}
   };
   reply.append(btn);tr.append(cell,reply);
   [r.country,JSON.parse(r.interests).map(t=>labels[t]).join(', '),r.source,r.campaign].forEach(v=>tr.append(el('td',v)));
   return tr;
  }));
 }
 $('#waSearch').oninput=draw;$('#waFilter').onchange=draw;draw();

}
for(const b of [$('#reloadEvent'),$('[data-page="event"]')])b.addEventListener('click',()=>eventList().catch(error));
scheduleForm.onsubmit=async e=>{
 e.preventDefault();
 try{await api('/api/admin/event',{starts:scheduleForm.elements.starts.value+':00-05:00',room:scheduleForm.elements.room.value});$('#error').textContent='Fecha y sala guardadas. Revisa la cola de avisos.';await eventList();await refreshEmail()}catch(e){error(e)}
};

const pwForm=$('#changePass');
pwForm.onsubmit=async e=>{
 e.preventDefault();
 const feedback=$('#pwResult'),save=pwForm.querySelector('button');
 const data=Object.fromEntries(new FormData(pwForm));
 if(data.new!==data.repeat){feedback.textContent='Las contraseñas nuevas no coinciden.';return}
 save.disabled=true;
 feedback.textContent='Guardando…';
 try{
  await api('/api/admin/password',data);
  pwForm.reset();
  sessionStorage.setItem('mnChanged','1');location.reload();
 }catch(err){feedback.textContent=err.message;save.disabled=false}
};
if(sessionStorage.getItem('mnChanged')==='1'){
 $('#loginMsg').textContent='Contraseña actualizada. Inicia sesión con tu nueva contraseña.';
 sessionStorage.removeItem('mnChanged');
}
$$('[data-page]').forEach(button=>button.addEventListener('click',()=>{
 if(button.dataset.page!=='settings'){pwForm.reset();$('#pwResult').textContent=''}
}));
