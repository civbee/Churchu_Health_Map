(function(){'use strict';
const $=id=>document.getElementById(id),TC={CHC:'#DC2626',PHC:'#2563EB',HWC:'#16A34A'},BC=['#0D9488','#84CC16','#F59E0B','#DC2626'];
const S={showRoute:true,mode:'fac',fac:null,vil:null,cat:'ALL',e:[5,10,15],min:null,max:null,rows:[],k:'d',asc:true};
const NOTE='exploratory distance band',rk=(v,f)=>{const k=Dist.road(v.i,f.i);return k===null?'Road route unavailable':k.toFixed(2)};
let map,V,F,vm=[],fm=[],L_={},line,routeL,cur=[null,null],RC={};
const j=u=>fetch(u).then(r=>{if(!r.ok)throw new Error(u+' ('+r.status+')');return r.json()});
Promise.all([j('data/distances.json'),j('data/villages.geojson'),j('data/churchu_boundary_derived.geojson'),j('data/bbbike_reference_outline.geojson'),j('data/road_distances.json').catch(()=>null)])
.then(init).catch(e=>{$('load').innerHTML='<div><b>Could not load data.</b><br>'+e.message+'<br>Serve the folder with a web server (python -m http.server), do not open index.html by double-click.</div>'});

function init([d,vp,bl,rf,rd]){Dist.load(d);Dist.setRoad(rd);V=Dist.V;F=Dist.F;
 map=L.map('map').setView([23.88,85.5],11);
 L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:18,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'}).addTo(map);
 L_.block=L.geoJSON(bl,{style:{color:'#1E3A5F',weight:2,dashArray:'6 4',fill:false}}).addTo(map);
 L_.ref=L.geoJSON(rf,{style:{color:'#94A3B8',weight:1.5,dashArray:'2 4',fill:false}});
 L_.vpoly=L.geoJSON(vp,{style:{color:'#64748B',weight:1,fillColor:'#64748B',fillOpacity:.04},onEachFeature:(f,l)=>{l.bindTooltip(f.properties.village_name+' (polygon)');l.on('click',()=>selV(V.findIndex(v=>v.code===f.properties.census_code)))}}).addTo(map);
 L_.vpts=L.layerGroup().addTo(map);
 V.forEach(v=>{const m=L.circleMarker([v.lat,v.lon],{radius:6,weight:1.5,color:'#fff',fillOpacity:.95,fillColor:'#64748B'}).bindTooltip(v.name,{permanent:true,direction:'right',offset:[6,0],className:'vl'}).on('click',()=>selV(v.i));vm.push(m);L_.vpts.addLayer(m)});
 ['CHC','PHC','HWC'].forEach(t=>L_[t]=L.layerGroup().addTo(map));
 F.forEach(f=>{const m=L.marker([f.lat,f.lon],{icon:icon(f),zIndexOffset:500}).bindTooltip(`${f.name} (${f.type})<br>Working coordinates, unverified`).on('click',()=>selF(f.i));fm.push(m);L_[f.type].addLayer(m)});
 L_.roads=L.layerGroup();
 map.fitBounds(L_.block.getBounds().pad(.03));map.on('zoomend',()=>map.getContainer().classList.toggle('zl',map.getZoom()>=13));
 $('sf').innerHTML='<option value="">Select facility</option>'+F.map(f=>`<option value="${f.i}">${f.name} (${f.type})</option>`).join('');
 $('sv').innerHTML='<option value="">Select village</option>'+V.map(v=>`<option value="${v.i}">${v.name} (${v.code})</option>`).join('');
 $('dl').innerHTML=V.map(v=>`<option value="${v.name}">`).join('')+F.map(f=>`<option value="${f.name}">`).join('');
 layerUI();wire();render();$('load').remove()}

function icon(f,sel){return L.divIcon({className:'',html:`<div class="fm ${f.type}${sel?' sel':''}"></div>`,iconSize:[18,18],iconAnchor:[9,9]})}
function layerUI(){const items=[['block','Block outline (derived, not certified)'],['ref','Reference outline (user-drawn)'],['vpoly','Village polygons'],['vpts','Village points'],['lab','Village names'],['CHC','CHC'],['PHC','PHC'],['HWC','HWC'],['route','Road route of selected pair'],['roads','Roads (OpenStreetMap, context only)']];
 $('ly').innerHTML=items.map(([k,t])=>`<label><input type="checkbox" data-l="${k}" ${['block','vpoly','vpts','lab','CHC','PHC','HWC','route'].includes(k)?'checked':''}>${t}</label>`).join('')+'<p class="n">Rivers and water bodies: no validated data loaded yet.</p>';
 $('ly').onchange=e=>{const k=e.target.dataset.l,on=e.target.checked;if(k==='lab'){map.getContainer().classList.toggle('nl',!on);return}if(k==='route'){S.showRoute=on;pair();return}
  if(k==='roads'&&on&&!L_.roads.getLayers().length){j('data/roads_clean.geojson').then(g=>{L_.roads.addLayer(L.geoJSON(g,{renderer:L.canvas(),style:f=>({color:/trunk|tertiary/.test(f.properties.highway)?'#B45309':'#9CA3AF',weight:/trunk|tertiary/.test(f.properties.highway)?2:1,opacity:.8})}).bindPopup('OpenStreetMap road. Network not yet validated.'))}).catch(x=>alert('Roads failed to load: '+x.message))}
  on?L_[k].addTo(map):map.removeLayer(L_[k])}}
function wire(){
 $('tg').onclick=()=>{$('sb').classList.toggle('h');setTimeout(()=>map.invalidateSize(),250)};
 $('mode').onclick=e=>{if(e.target.dataset.m)setMode(e.target.dataset.m)};
 $('sf').onchange=e=>selF(e.target.value===''?null:+e.target.value);$('sv').onchange=e=>selV(e.target.value===''?null:+e.target.value);
 $('cat').onchange=e=>{S.cat=e.target.value;render()};
 ['e0','e1','e2'].forEach((id,i)=>$(id).onchange=()=>{const a=['e0','e1','e2'].map(x=>+$(x).value);if(a[0]>0&&a[0]<a[1]&&a[1]<a[2]){S.e=a;render()}else{alert('Bands must increase: band 1 < band 2 < band 3');['e0','e1','e2'].forEach((x,n)=>$(x).value=S.e[n])}});
 $('dmin').onchange=$('dmax').onchange=()=>{S.min=$('dmin').value===''?null:+$('dmin').value;S.max=$('dmax').value===''?null:+$('dmax').value;render()};
 $('q').onchange=e=>{const t=e.target.value.trim().toLowerCase(),v=V.find(x=>x.name.toLowerCase()===t),f=F.find(x=>x.name.toLowerCase()===t);if(f){selF(f.i);map.setView([f.lat,f.lon],14)}else if(v){selV(v.i);map.setView([v.lat,v.lon],14)}};
 $('rs').onclick=()=>{S.fac=S.vil=null;S.cat='ALL';S.min=S.max=null;S.mode='fac';['sf','sv','q','dmin','dmax'].forEach(i=>$(i).value='');$('cat').value='ALL';map.closePopup();map.fitBounds(L_.block.getBounds().pad(.03));render()};
 $('tb').onclick=e=>{const th=e.target.closest('th'),tr=e.target.closest('tr.r');if(th){const k=th.dataset.k;S.asc=S.k===k?!S.asc:true;S.k=k;table()}else if(tr){const i=+tr.dataset.i;S.mode==='vil'?selF(i):selV(i)}};
 $('c1').onclick=()=>Dist.save('table_distances.csv',Dist.csv(HEAD,S.rows.map(csvRow)));
 $('c2').onclick=()=>Dist.save('nearest_facility_analysis.csv',Dist.csv(['Village Name','Census Village Code','Nearest Facility (all)','Distance (km)','Nearest CHC','CHC km','Nearest PHC','PHC km','Nearest HWC','HWC km'],V.map(v=>{const a=Dist.nearest(v.i),r=[v.name,v.code,a.f.name,a.d.toFixed(3)];['CHC','PHC','HWC'].forEach(t=>{const n=Dist.nearest(v.i,t);r.push(n.f.name,n.d.toFixed(3))});return r})));
 $('c3').onclick=()=>Dist.save('village_facility_all_pairs.csv',Dist.csv(HEAD,V.flatMap(v=>F.map(f=>csvRow({v,f,d:Dist.km(v.i,f.i)})))))}
const HEAD=['Village Name','Census Village Code','Facility Name','Facility Type','Straight-Line Distance (km)','Road Distance (km)','Accessibility Category (exploratory)'];
const csvRow=r=>[r.v.name,r.v.code,r.f.name,r.f.type,r.d.toFixed(3),rk(r.v,r.f),Dist.labels(S.e)[Dist.band(r.d,S.e)]];
function setMode(m){S.mode=m;render()}
function selF(i){S.fac=i;$('sf').value=i===null?'':i;if(i!==null&&S.mode==='near')S.mode='fac';render()}
function selV(i){S.vil=i;$('sv').value=i===null?'':i;render();if(i!==null)vilPopup(i)}
function rows(){let r=[];
 if(S.mode==='fac'&&S.fac!==null)r=V.map(v=>({v,f:F[S.fac],d:Dist.km(v.i,S.fac)}));
 else if(S.mode==='vil'&&S.vil!==null)r=F.map(f=>({v:V[S.vil],f,d:Dist.km(S.vil,f.i),key:f.i}));
 else if(S.mode==='near')r=V.map(v=>{const n=Dist.nearest(v.i,S.cat);return{v,f:n.f,d:n.d}});
 return r.filter(x=>(S.min===null||x.d>=S.min)&&(S.max===null||x.d<=S.max))}
function render(){
 document.querySelectorAll('#mode button').forEach(b=>b.classList.toggle('on',b.dataset.m===S.mode));
 S.rows=rows();const bands=Dist.labels(S.e),ok=new Map();S.rows.forEach(r=>ok.set(S.mode==='vil'?r.f.i:r.v.i,r));
 V.forEach(v=>{const r=ok.get(v.i),m=vm[v.i],col=(S.mode==='vil')?'#64748B':(r?BC[Dist.band(r.d,S.e)]:'#CBD5E1');
  m.setStyle({fillColor:col,radius:v.i===S.vil?9:6,color:v.i===S.vil?'#111':'#fff',weight:v.i===S.vil?3:1.5,fillOpacity:(S.mode==='vil'||r)?.95:.35})});
 F.forEach(f=>fm[f.i].setIcon(icon(f,f.i===S.fac)));
 pair();cards(bands);table()}
function pair(){if(line){map.removeLayer(line);line=null}if(routeL){map.removeLayer(routeL);routeL=null}cur=[null,null];let v=S.vil,f=S.fac,d;if(v===null)return;
 if(S.mode==='near'){const n=Dist.nearest(v,S.cat);f=n.f.i;d=n.d}else if(f===null)return;else d=Dist.km(v,f);
 line=L.polyline([[V[v].lat,V[v].lon],[F[f].lat,F[f].lon]],{color:'#1E3A5F',weight:3,dashArray:'6 6'}).addTo(map)
  .bindTooltip(`${V[v].name} \u2194 ${F[f].name}<br>Straight: ${d.toFixed(2)} km | Road: ${(Dist.road(v,f)!=null?Dist.road(v,f).toFixed(2)+' km':rk(V[v],F[f])||'unavailable')}`,{permanent:true,className:'pl',direction:'center'});cur=[v,f];drawRoute(v,f)}
function drawRoute(v,f){if(!S.showRoute||Dist.road(v,f)===null)return;
 (RC[f]||(RC[f]=j('data/routes/f'+f+'.json').catch(()=>({})))).then(R=>{const p=R[v];if(!p||cur[0]!==v||cur[1]!==f)return;if(routeL)map.removeLayer(routeL);
  routeL=L.layerGroup([L.polyline(p,{color:'#0D9488',weight:5,opacity:.9}).bindTooltip('Road route: '+Dist.road(v,f).toFixed(2)+' km (OpenStreetMap roads, unverified)'),
   L.polyline([[V[v].lat,V[v].lon],p[0]],{color:'#0D9488',weight:2,dashArray:'3 5'}),L.polyline([p[p.length-1],[F[f].lat,F[f].lon]],{color:'#0D9488',weight:2,dashArray:'3 5'})]).addTo(map)})}

function cards(b){const n=t=>F.filter(f=>f.type===t).length,r=S.rows,w=[];
 const mean=r.length?(r.reduce((s,x)=>s+x.d,0)/r.length):null,mx=r.length?r.reduce((a,x)=>x.d>a.d?x:a,r[0]):null;
 const nm=x=>x?(S.mode==='vil'?x.f.name:x.v.name):'';
 const c=[[V.length,'village/town units'],[F.length,`facilities (${n('CHC')} CHC, ${n('PHC')} PHC, ${n('HWC')} HWC)`],[mean===null?'\u2013':mean.toFixed(2)+' km','mean distance in view'],[mx?mx.d.toFixed(2)+' km':'\u2013','maximum: '+nm(mx)]];
 $('cards').innerHTML=c.map(([a,t])=>`<div class="cd"><b>${a}</b><span>${t}</span></div>`).join('');
 const cnt=[0,0,0,0];r.forEach(x=>cnt[Dist.band(x.d,S.e)]++);
 $('leg').innerHTML=(r.length?'':'<div>Choose a facility, village or nearest-facility mode.</div>')+b.map((t,i)=>`<div><i style="background:${BC[i]}"></i>${t}: <b>${cnt[i]}</b> ${S.mode==='vil'?'facilities':'villages'}</div>`).join('')+(S.mode==='near'?`<div class="n">Coloured by distance to nearest ${S.cat==='ALL'?'facility (any type)':S.cat}.</div>`:'')+'<div class="n">'+(S.mode==='vil'?'Villages shown grey: pick a facility to colour them.':'Village point colour = '+NOTE+'.')+'</div>'}
function table(){const r=[...S.rows],K={v:x=>x.v.name,c:x=>x.v.code,f:x=>x.f.name,t:x=>x.f.type,d:x=>x.d,b:x=>Dist.band(x.d,S.e)},k=K[S.k]||K.d;
 r.sort((a,b)=>(k(a)>k(b)?1:k(a)<k(b)?-1:0)*(S.asc?1:-1));const bl=Dist.labels(S.e);
 const th=[['v','Village'],['c','Code'],['f','Facility'],['t','Type'],['d','Straight km'],['r','Road km'],['b','Band']].map(([a,t])=>`<th data-k="${a}">${t}${S.k===a?(S.asc?' \u25B2':' \u25BC'):''}</th>`).join('');
 $('tb').innerHTML=`<tr>${th}</tr>`+(r.length?r.map(x=>`<tr class="r" data-i="${S.mode==='vil'?x.f.i:x.v.i}"><td>${x.v.name}</td><td>${x.v.code}</td><td>${x.f.name}</td><td>${x.f.type}</td><td>${x.d.toFixed(2)}</td><td>${rk(x.v,x.f)}</td><td>${bl[Dist.band(x.d,S.e)]}</td></tr>`).join(''):'<tr><td colspan="7">Select a facility (Facility mode) or a village (Village mode), or use Nearest facility mode.</td></tr>')}
function vilPopup(i){const v=V[i],el=document.createElement('div');
 const ns=['CHC','PHC','HWC'].map(t=>{const n=Dist.nearest(i,t);return`<br>Nearest ${t}: <b>${n.f.name}</b>, ${n.d.toFixed(2)} km`}).join('');
 el.innerHTML=`<b>${v.name}</b><br>Census code: ${v.code}<br>Churchu, Hazaribagh, Jharkhand<br>Representative point: ${v.lat.toFixed(5)}, ${v.lon.toFixed(5)}${ns}<br><small>Straight-line, from one representative point.</small><br><button class="b">View Distance Analysis</button>`;
 el.querySelector('button').onclick=()=>{S.mode='vil';render()};L.popup().setLatLng([v.lat,v.lon]).setContent(el).openOn(map)}
})();
