/* The intake logic exactly as it runs in site/index.html (lines 820-841 and 851-861),
   with only the DOM reads replaced by arguments. Used as the parity reference. */
/* eslint-disable */
// @ts-nocheck

export function refScan(t) {
  var ADDR=/\b\d{1,6}\s+(?:[NSEW]\.?\s+)?(?:[A-Z][a-z]+\s+){1,3}(?:St|Street|Ave|Avenue|Rd|Road|Dr|Drive|Ln|Lane|Ct|Court|Blvd|Boulevard|Way|Trl|Trail|Pl|Place|Cir|Circle|Pkwy|Parkway|Hwy|Highway|Ter|Terrace|Loop)\b\.?/g;
  var LOAN=/\b(?:loan|order|file|case)\s*(?:#|no\.?|number)?\s*:?\s*([A-Z0-9][A-Z0-9-]{5,})/gi;
  function esc(s){return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
  var hits=[], m;
  ADDR.lastIndex=0; while((m=ADDR.exec(t))&&hits.length<6){hits.push('Possible address: <code>'+esc(m[0])+'</code>');}
  LOAN.lastIndex=0; while((m=LOAN.exec(t))&&hits.length<8){ if(!/SAMPLE/i.test(m[1])) hits.push('Possible loan or file number: <code>'+esc(m[0])+'</code>');}
  return hits;
}

export function refCompose(v) {
  var lines=['Free draft request','','Form: '+(v.form?v.form:'Not sure')];
  if(v.due.trim()) lines.push('Due back to client: '+v.due.trim());
  if(v.email.trim()) lines.push('Send the draft to: '+v.email.trim());
  lines.push('Identifiers removed: yes','','REVISION REQUEST, AS RECEIVED','',v.request.trim(),'','MY NOTES','',v.notes.trim()||'(none)');
  return lines.join('\n');
}

export function refValidate(v) {
  var ok=true, first=null;
  var noReq=!v.request.trim(); if(noReq){ok=false;first=first||'request';}
  var badMail=v.email.trim()&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.email.trim()); if(badMail){ok=false;first=first||'email';}
  var noRed=!v.redacted; if(noRed){ok=false;first=first||'redacted';}
  return {ok:ok, first:first, errors:{request:noReq, email:!!badMail, redacted:noRed}};
}

export function refMailto(to, body) {
  var subject='Free draft request';
  var long=body.length>1800;
  var mailBody=long?'My revision request and notes are pasted below.\n\n(paste here)':body;
  return {long:long, href:'mailto:'+to+'?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent(mailBody)};
}

export function refPayload(v) {
  return JSON.stringify({form:v.form,due:v.due,email:v.email,request:v.request,notes:v.notes,redacted:true});
}
