const codes="AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS XK YE YT ZA ZM ZW".split(" ");
if(location.search.includes('preview=mobile'))document.body.classList.add('mobile-preview');
// Abrir la portada aunque el navegador conserve la posición de la inscripción.
if(typeof window!=='undefined' && (window.matchMedia('(max-width:920px)').matches || document.body.classList.contains('mobile-preview'))){
 if(location.hash==='#form')history.replaceState(history.state,'',location.pathname+location.search);
 if(!location.hash){
  history.scrollRestoration='manual';
  let interacted=false;
  for(const event of ['pointerdown','keydown','wheel','touchstart']){
   window.addEventListener(event,()=>{interacted=true},{once:true,passive:true});
  }
  const start=()=>{if(!interacted && !location.hash)window.scrollTo({top:0,behavior:'instant'})};
  start();
  window.addEventListener('pageshow',start,{once:true});
 }
}
function colombiaSchedule(iso){
 const date=new Date(iso),timeZone='America/Bogota';
 const day=date.toLocaleDateString('es-CO',{timeZone,weekday:'long',day:'numeric',month:'long',year:'numeric'});
 const hour=date.toLocaleTimeString('en-US',{timeZone,hour:'numeric',minute:'2-digit',hour12:true});
 return [day[0].toUpperCase()+day.slice(1),hour];
}
const form=document.querySelector('#form'),statusBox=document.querySelector('#status'),submitButton=form.querySelector('button');
const countries=new Intl.DisplayNames(['es'],{type:'region'});
form.elements.country.add(new Option('Selecciona tu país',''));
codes.map(c=>[countries.of(c),c]).sort((a,b)=>a[0].localeCompare(b[0],'es')).forEach(pair=>form.elements.country.add(new Option(...pair)));
fetch('/api/event').then(r=>r.json()).then(data=>{
 if(data.controller)document.querySelector('#owner').textContent=data.controller;
 const contact=document.querySelector('footer a');contact.textContent=data.contact;contact.href='mailto:'+data.contact;
 if(data.starts){
  const [day,hour]=colombiaSchedule(data.starts);
  const date=document.createElement('time'),clock=document.createElement('strong'),zone=document.createElement('span');
  date.dateTime=data.starts;date.textContent=day;
  clock.textContent=hour;zone.textContent='Hora de Colombia';
  document.querySelector('#when').replaceChildren(date,clock,zone);
 }
 if(!data.open)statusBox.textContent='Inscripciones cerradas por el momento.';
 if(data.open){submitButton.disabled=false;statusBox.textContent='Recibirás un correo para confirmar tu inscripción.'}
}).catch(()=>statusBox.textContent='No pudimos consultar la disponibilidad. Vuelve a intentarlo.');
form.onsubmit=async e=>{
 e.preventDefault();submitButton.disabled=true;submitButton.setAttribute("aria-busy","true");statusBox.textContent="Registrando tu solicitud…";
 const d=Object.fromEntries(new FormData(form)),q=new URLSearchParams(location.search);
 const topics=[form.elements.topic.value];
 if(d.business)topics.push('business');
 try{
 const r=await fetch('/api/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...d,topics,event:!!d.event,adult:!!d.event,consent:!!d.event,source:q.get('utm_source')||'direct',campaign:q.get('utm_campaign')||'masterclass'})});
 if(r.status===409 || r.status===503){statusBox.textContent="Inscripciones cerradas por el momento.";return}
 if(r.status===429){statusBox.textContent="Demasiados intentos. Espera antes de volver a intentarlo.";submitButton.disabled=false;return}
 if(!r.ok)throw Error();
 const item=(tag,text)=>Object.assign(document.createElement(tag),{textContent:text});
 const resend=item('button','Solicitar otro correo');
 resend.type='button';
 const wa=Object.assign(item('a','Pedir enlace por WhatsApp'),{className:'wa',href:'https://wa.me/573103363830?text=Hola%2C%20me%20inscrib%C3%AD%20en%20la%20masterclass%20de%20MarketNexus.%20Quiero%20recibir%20el%20enlace%20por%20WhatsApp.',target:'_blank',rel:'noopener noreferrer'});
 const info=item('p','');
 info.setAttribute('role','status');
 form.replaceChildren(item('h2','1. Confirma tu correo'),item('p','Busca el mensaje de MarketNexus en '+d.email+'. Revisa también Spam y Promociones. Si aparece en Spam, márcalo como correo deseado. Abre el enlace y pulsa Confirmar.'),resend,info,item('h2','2. Escríbenos por WhatsApp'),item('p','Envía el mensaje al +57 310 336 3830. Te compartiremos el acceso por ese chat cuando esté disponible.'),wa);
 form.tabIndex=-1;form.focus({preventScroll:true});form.scrollIntoView({block:'start'});
 function cooldown(){
   resend.disabled=true;
   const end=Date.now()+120000;
   const tick=()=>{
     const seconds=Math.ceil((end-Date.now())/1000);
     resend.textContent=seconds>0?'Solicitar otro correo en '+seconds+' s':'Solicitar otro correo';
     if(seconds<=0){clearInterval(timer);resend.disabled=false}
   };
   const timer=setInterval(tick,1000);tick();
 }
 cooldown();
 resend.onclick=async()=>{
   resend.disabled=true;
   try{
     const response=await fetch('/api/event/resend',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email:d.email,website:d.website})});
     if(!response.ok)throw Error();
     info.textContent='Si falta confirmar y han pasado dos minutos desde el envío, podrás recibir otro mensaje. Máximo dos reenvíos en 24 horas.';
   }catch{info.textContent='No pudimos procesar el reenvío. Puedes escribirnos por WhatsApp.'}
   cooldown();
 };
 }catch{statusBox.textContent='No se pudo procesar tu solicitud. Inténtalo más tarde.';submitButton.disabled=false}
 finally{submitButton.removeAttribute("aria-busy")}
};

