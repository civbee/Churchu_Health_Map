/* Distance data helpers. Distances are precomputed geodesic km (data/distances.json). */
const Dist={
  ap:null,
  load(d){this.d=d;this.V=d.vil.map((a,i)=>({i,code:a[0],name:a[1],lat:a[2],lon:a[3]}));
    this.F=d.fac.map((a,i)=>({i,id:a[0],name:a[1],type:a[2],lat:a[3],lon:a[4]}));},
  setRoad(r){this.rd=r||null},
  setAllPairs(p){this.ap=p||null},
  road(v,f){return this.rd&&this.rd.status[v][f]==='ok'?this.rd.km[v][f]:null},
  anyRoad(kindA,iA,kindB,iB){
    const kA=kindA==='v'?'v':'f',kB=kindB==='v'?'v':'f';
    if(this.ap){
      const blk=this.ap[kA+kB];
      if(!blk||!blk.km||!blk.km[iA]||!blk.status||blk.status[iA][iB]!=='ok')return null;
      const val=blk.km[iA][iB];
      return (val===null||val===undefined||Number.isNaN(Number(val)))?null:Number(val);
    }
    return (kA==='v'&&kB==='f')?this.road(iA,iB):null;
  },
  km(v,f){return this.d.km[v][f]},
  nearest(v,cat){let b=null;for(const f of this.F){if(cat&&cat!=='ALL'&&f.type!==cat)continue;
    const k=this.km(v,f.i);if(!b||k<b.d)b={f,d:k}}return b},
  band(k,e){const i=e.findIndex(x=>k<=x);return i<0?e.length:i},
  labels(e){return[`0\u2013${e[0]} km`,`>${e[0]}\u2013${e[1]} km`,`>${e[1]}\u2013${e[2]} km`,`>${e[2]} km`]},
  csv(head,rows){const q=x=>'"'+String(x).replace(/"/g,'""')+'"';return[head,...rows].map(r=>r.map(q).join(',')).join('\r\n')},
  save(name,text){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff'+text],{type:'text/csv'}));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500)}
};
