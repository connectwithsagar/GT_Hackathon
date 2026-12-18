'use strict';
const $ = id => document.getElementById(id);
const favorites = new Set();
let version=0, lastContext=null;
function element(tag,cls,value){const e=document.createElement(tag);if(cls)e.className=cls;if(value!==undefined)e.textContent=value;return e;}
function context(){
  return {query:$('query').value,city:$('city').value,category:$('category').value,scenario:$('scenario').value,
    preference:$('preference').value,budget:$('budget').value===''?null:Number($('budget').value),favorites:[...favorites]};
}
function favoriteCount(){$('favorites-count').textContent=favorites.size+' session favorite'+(favorites.size===1?'':'s');}
function card(product){
  const card=element('article','card');const top=element('div','card-top');
  const favorite=element('button','favorite',favorites.has(product.id)?'Saved':'☆ Favorite');favorite.type='button';
  favorite.setAttribute('aria-pressed',String(favorites.has(product.id)));
  favorite.addEventListener('click',()=>{
    if(favorites.has(product.id))favorites.delete(product.id);else favorites.add(product.id);
    favoriteCount();
    if(lastContext) search({...lastContext,favorites:[...favorites]});
  });
  top.append(element('span','category',product.category),favorite);card.append(top);
  card.append(element('h3','',product.name),element('div','price','₹'+product.price),
    element('p','meta',product.temperature.charAt(0).toUpperCase()+product.temperature.slice(1)+' · '+product.tags.join(' · ')),
    element('div','score',product.score+' match points'));
  const list=element('ul','reasons');
  if(!product.factors.length) list.append(element('li','','Available within selected filters; no positive match signal.'));
  for(const factor of product.factors){const item=element('li','');item.append(element('span','',factor.label),element('strong','', '+'+factor.points));list.append(item);}
  card.append(list);return card;
}
async function search(payload){
  const n=++version;
  $('recommend').disabled=true;$('error').textContent='';$('status').textContent='Ranking products…';
  try{
    const response=await fetch('/api/recommend',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload),cache:'no-store'});
    const data=await response.json();
    if(n!==version)return;
    if(!response.ok)throw Error(data.message||'Unable to rank products.');
    lastContext={...payload,favorites:[...favorites]};
    $('products').replaceChildren();
    $('status').textContent=data.eligible+' eligible product'+(data.eligible===1?'':'s')+' · '+payload.city+' demo catalog';
    $('notice').hidden=false;$('notice').textContent=data.query_notice;
    if(!data.items.length)$('products').append(element('p','empty','No products match all filters. Try another city, category or budget.'));
    else data.items.forEach(product=>$('products').append(card(product)));
  }catch(error){
    if(n===version){$('error').textContent=error.message;$('status').textContent='Recommendation unavailable.';$('products').replaceChildren();}
  }finally{if(n===version)$('recommend').disabled=false;}
}
$('context').addEventListener('submit',event=>{event.preventDefault();search(context());});
$('reset').addEventListener('click',()=>{version++;favorites.clear();lastContext=null;$('context').reset();favoriteCount();$('products').replaceChildren();$('notice').hidden=true;$('error').textContent='';$('recommend').disabled=false;$('status').textContent='Select a context to begin.';search(context());});
favoriteCount();search(context());
