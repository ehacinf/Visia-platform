export const API_URL=import.meta.env.VITE_API_URL||'http://localhost:8000/api/v1';
export type RequestOptions=RequestInit&{organizationId?:string};
export async function api<T>(path:string,options:RequestOptions={}):Promise<T>{
  const token=localStorage.getItem('visia_token'); const headers=new Headers(options.headers);
  if(token) headers.set('Authorization',`Bearer ${token}`); if(options.organizationId) headers.set('X-Organization-Id',options.organizationId); if(options.body) headers.set('Content-Type','application/json');
  const response=await fetch(`${API_URL}${path}`,{...options,headers});
  if(response.status===401){localStorage.removeItem('visia_token'); if(location.pathname!='/login') location.assign('/login')}
  if(!response.ok){let detail='No fue posible completar la operación';try{detail=(await response.json()).detail||detail}catch{} throw new Error(detail)}
  return response.json();
}
export const formatDate=(value:string)=>new Intl.DateTimeFormat('es-CL',{dateStyle:'medium',timeStyle:'short'}).format(new Date(value));
export const labelStatus=(value:string)=>({online:'En línea',offline:'Desconectado',degraded:'Degradado',stale:'Desactualizado',open:'Abierto',acknowledged:'Reconocido',confirmed:'Confirmado',false_alarm:'Falsa alarma',closed:'Cerrado',running:'Activo',stopped:'Detenido'}[value]||value);

