const token=new URLSearchParams(location.search).get("token")||"";
const eventMode=new URLSearchParams(location.search).get('event')==='1';
const msg=document.querySelector('#message'),yes=document.querySelector('#confirm'),no=document.querySelector('#unsubscribe');
if(eventMode){
 document.querySelector('h1').textContent='Masterclass de Bolsa de Valores';
 document.querySelector('.card p').textContent='Confirma tu correo para recibir los avisos de la clase. El enlace de acceso se entrega por WhatsApp.';
 yes.textContent='Confirmar mi inscripción';no.textContent='Cancelar inscripción';
}
async function action(action){
 yes.disabled=no.disabled=true;
 try{
  const r=await fetch('/api/preferences',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token,action,event:eventMode})});
  if(!r.ok)throw Error();
  msg.textContent='Solicitud procesada / Request processed / Solicitação processada';
  if(eventMode){
   msg.textContent=action==='confirm'?'Correo confirmado. Para recibir el enlace, envía el mensaje por WhatsApp al +57 310 336 3830. ':'Inscripción cancelada.';
   if(action==='confirm'){
    const {ref}=await r.json();
    msg.append(document.createTextNode(' Tu referencia es '+ref+'. '));
    msg.append(Object.assign(document.createElement('a'),{href:'https://wa.me/573103363830?text=Hola%2C%20me%20inscrib%C3%AD%20en%20la%20masterclass%20de%20MarketNexus.%20Quiero%20recibir%20el%20enlace%20por%20WhatsApp.%20Referencia%20'+encodeURIComponent(ref),textContent:'Pedir enlace por WhatsApp',target:'_blank',rel:'noopener noreferrer'}));
    yes.hidden=true;
   }
  }
 }catch{msg.textContent='No pudimos procesar tu solicitud. Contacta con MarketNexus.'}
 finally{yes.disabled=no.disabled=false}
}
document.querySelector("#confirm").onclick=()=>action("confirm");document.querySelector("#unsubscribe").onclick=()=>action("unsubscribe");
