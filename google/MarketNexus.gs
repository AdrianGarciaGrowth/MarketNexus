function instalar() {
  solicitar({action:'check'});
  ScriptApp.getProjectTriggers().filter(t=>t.getHandlerFunction()==='procesar').forEach(t=>ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('procesar').timeBased().everyMinutes(1).create();
  procesar();
}
function solicitar(payload) {
  const key=PropertiesService.getScriptProperties().getProperty('EVENT_KEY');
  if(!key)throw Error('Falta EVENT_KEY en las propiedades del proyecto');
  const r=UrlFetchApp.fetch('https://marketnexus.pythonanywhere.com/api/event-worker',{
    method:'post',contentType:'application/json',headers:{'X-Event-Key':key},
    payload:JSON.stringify(payload),followRedirects:false,muteHttpExceptions:true
  });
  if(r.getResponseCode()!==200)throw Error('Error de conexión '+r.getResponseCode());
  return JSON.parse(r.getContentText());
}
function procesar() {
  const lock=LockService.getScriptLock();
  if(!lock.tryLock(1000))return;
  try {
    const n=Math.min(15,MailApp.getRemainingDailyQuota());
    solicitar({action:'heartbeat',quota:n});
    for(let i=0;i<n;i++){
      const m=solicitar({action:'next'});
      if(!m.to)break;
      if(!/^[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+$/.test(m.to))throw Error('Destinatario inválido');
      MailApp.sendEmail({to:m.to,subject:m.subject,body:m.body,htmlBody:m.html||m.body,name:'MarketNexus'});
      solicitar({action:'sent',id:m.id,claim:m.claim});
    }
  }finally{lock.releaseLock()}
}
