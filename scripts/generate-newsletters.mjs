import { readdir, readFile, writeFile } from "node:fs/promises";
function renderNewsletters(names) {
  const escapeHtml = s => s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const editions=names.filter(name=>/\.pdf$/i.test(name)).map(name=>{
    const base=name.replace(/\.pdf$/i,"");
    const match=base.match(/^(\d{4}-\d{2}-\d{2})(?:[\s_-]+(.*))?$/);
    let date=null;
    if(match){const d=new Date(match[1]+"T00:00:00Z");if(!isNaN(d.getTime())&&d.toISOString().slice(0,10)===match[1])date=match[1]}
    const raw=date?(match[2]||"Newsletter semanal"):base;
    const title=raw.replace(/[_-]+/g," ").trim()||"Newsletter semanal";
    return {name,date,title};
  }).sort((a,b)=>(b.date||"").localeCompare(a.date||"")||a.title.localeCompare(b.title,"es"));
  if(!editions.length)return '<div class="newsletter-empty"><p>Las próximas newsletters estarán disponibles aquí. Todavía no se ha publicado ninguna edición.</p></div>';
  return '<ul class="newsletter-list">'+editions.map((e,i)=>{
    const date=e.date?new Intl.DateTimeFormat("es-ES",{day:"numeric",month:"long",year:"numeric",timeZone:"UTC"}).format(new Date(e.date+"T00:00:00Z")):null;
    const url="newsletters/"+encodeURIComponent(e.name);
    const label=escapeHtml(e.title+(date?" · "+date:""));
    return '<li class="newsletter-item"><div class="newsletter-meta">'+(date?'<time datetime="'+e.date+'">'+escapeHtml(date)+'</time>':'<span>Sin fecha indicada</span>')+(i===0&&date?' <span class="newsletter-latest">Última edición fechada</span>':'')+'<span>· PDF</span></div><h3>'+escapeHtml(e.title)+'</h3><div class="newsletter-actions"><a class="newsletter-button" href="'+escapeHtml(url)+'" target="_blank" rel="noopener" aria-label="Leer '+label+' (PDF, nueva pestaña)">Leer PDF</a><a class="newsletter-download" href="'+escapeHtml(url)+'" download aria-label="Descargar '+label+' (PDF)">Descargar</a></div></li>';
  }).join("\n")+'</ul>';
}
const root=new URL("../",import.meta.url);
const folder=new URL("newsletters/",root);
const entries=await readdir(folder,{withFileTypes:true});
const names=entries.filter(entry=>entry.isFile()).map(entry=>entry.name);
const page=new URL("newsletter.html",root);
const html=await readFile(page,"utf8");
const marker=/<!-- NEWSLETTER_LIST_START -->[\s\S]*?<!-- NEWSLETTER_LIST_END -->/;
if(!marker.test(html))throw new Error("No se encuentra el marcador del archivo de newsletters.");
await writeFile(page,html.replace(marker,()=>`<!-- NEWSLETTER_LIST_START -->\n${renderNewsletters(names)}\n<!-- NEWSLETTER_LIST_END -->`));
console.log("Newsletters publicadas: "+names.filter(name=>/\.pdf$/i.test(name)).length);
