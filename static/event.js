const codes="AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS XK YE YT ZA ZM ZW".split(" ");
const form=document.querySelector('#form'),statusBox=document.querySelector('#status'),submitButton=form.querySelector('button');
const countries=new Intl.DisplayNames(['es'],{type:'region'});
form.elements.country.add(new Option('Selecciona tu país',''));
codes.map(c=>[countries.of(c),c]).sort((a,b)=>a[0].localeCompare(b[0],'es')).forEach(pair=>form.elements.country.add(new Option(...pair)));
fetch('/api/event').then(r=>r.json()).then(data=>{
 if(data.controller)document.querySelector('#owner').textContent=data.controller;
 const contact=document.querySelector('footer a');contact.textContent=data.contact;contact.href='mailto:'+data.contact;
 if(data.starts)document.querySelector('#when').textContent=new Date(data.starts).toLocaleString('es',{dateStyle:'full',timeStyle:'long'})+'. ';
 if(data.open){submitButton.disabled=false;statusBox.textContent='Recibirás un correo para confirmar tu inscripción.'}
}).catch(()=>statusBox.textContent='No pudimos consultar la disponibilidad. Vuelve a intentarlo.');
form.onsubmit=async e=>{
 e.preventDefault();submitButton.disabled=true;
 const d=Object.fromEntries(new FormData(form)),q=new URLSearchParams(location.search);
 const topics=[['forex','stocks','options','automation','technical'][form.elements.topic.selectedIndex]];
 if(d.business)topics.push('business');
 try{
 const r=await fetch('/api/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...d,topics,event:!!d.event,adult:!!d.event,consent:!!d.event,source:q.get('utm_source')||'direct',campaign:q.get('utm_campaign')||'masterclass'})});
 if(!r.ok)throw Error();
 form.replaceChildren(Object.assign(document.createElement('h2'),{textContent:'Revisa tu correo'}),Object.assign(document.createElement('p'),{textContent:'Si es tu primera inscripción, confirma tu lugar desde el mensaje de MarketNexus. Revisa también la carpeta de spam. Si ya te registraste, tu solicitud anterior se conserva.'}));
 }catch{statusBox.textContent='No se pudo procesar tu solicitud. Inténtalo más tarde.';submitButton.disabled=false}
};
