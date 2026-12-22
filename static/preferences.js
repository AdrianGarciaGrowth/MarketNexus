const token=new URLSearchParams(location.search).get("token")||"";
async function action(action){const r=await fetch("/api/preferences",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({token,action,event:new URLSearchParams(location.search).get("event")==="1"})});document.querySelector("#message").textContent=r.ok?"Solicitud procesada / Request processed / Solicitação processada":"Error. Contact MarketNexus."}
document.querySelector("#confirm").onclick=()=>action("confirm");document.querySelector("#unsubscribe").onclick=()=>action("unsubscribe");
