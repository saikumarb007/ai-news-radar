const categories=['All','Model releases','AI research','Business use cases','Incidents','Regulation'];
let active='All';
const tabs=document.getElementById('tabs'), feed=document.getElementById('feed'), search=document.getElementById('search');
function el(tag,cls,txt){const n=document.createElement(tag);if(cls)n.className=cls;if(txt)n.textContent=txt;return n;}
function link(url,label){const a=el('a','',label);try{const u=new URL(url);if(!['https:','http:'].includes(u.protocol))return a;a.href=u.href;a.target='_blank';a.rel='noopener noreferrer';}catch{}return a;}
function card(category,title,summary,url,label){const c=el('article','card');c.append(el('div','category',category),el('h3','',title));if(summary)c.append(el('p','meta',summary));c.append(link(url,label));return c;}
function render(){tabs.replaceChildren();for(const cat of categories){const b=el('button',cat===active?'active':'',cat);b.type='button';b.setAttribute('aria-pressed',String(cat===active));b.onclick=()=>{active=cat;render();};tabs.append(b);}
const q=search.value.trim().toLowerCase();const matches=x=>(active==='All'||x.category===active)&&Object.values(x).join(' ').toLowerCase().includes(q);
const stories=STORIES.filter(matches).sort((a,b)=>String(b.date).localeCompare(String(a.date)));feed.replaceChildren();document.getElementById('heading').textContent=active==='All'?'Latest updates':active;
for(const s of stories){feed.append(card(s.category,s.title,[s.summary,s.source,s.date].filter(Boolean).join(' · '),s.url,'Read original →'));}
if(!stories.length)feed.append(el('div','empty','No published updates yet for this view. Explore the original sources below.'));
const directory=document.getElementById('directory');directory.replaceChildren();for(const s of SOURCES.filter(matches))directory.append(card(s.category,s.name,'Official or original source directory',s.url,'Visit source →'));
if(!directory.children.length)directory.append(el('div','empty','No matching sources.'));}
search.addEventListener('input',render);render();
