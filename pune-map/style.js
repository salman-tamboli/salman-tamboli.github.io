// Pune map style. buildStyle(theme) returns a MapLibre style; themes: map | real | night | satellite
const THEMES = {
  map: { bg:'#f2f0eb', land:{park:'#c5e8c0',grass:'#d6edc8',golf:'#c2e6b4',fairway:'#b0dea0',green:'#9fd48f',sand:'#ece2c6',farm:'#e6edcf',pitch:'#b7e0ae',cemetery:'#cfe3c6',edu:'#f3ead3',med:'#fbe3e0',mil:'#e6e6da',ind:'#e6e5e8',rail:'#e3e2e4',com:'#f7ecdc',res:'#f0ede7',ped:'#eeeae2',wood:'#b2dba9',scrub:'#cbe5b9'},
    water:'#8fcdea', stream:'#8fcdea', pool:'#79c9e6',
    road:{hw:'#8fa6bd',main:'#a9bccd',mid:'#ffffff',small:'#ffffff',foot:'#ddd5c6'}, caseHw:'#73899f', caseMain:'#8ea3b6', caseMid:'#d3d5d9', dash:'rgba(255,255,255,.75)',
    rail:'#a6a6ac', bld:['#e9e6df','#e4e1da','#ede9e1','#e2dcd2','#e0e1e2','#eae1d4','#dedad2','#efece5','#cfdbe3','#dadde0','#dcd8d2','#d3dde2','#ead6ca','#e6d0c3'], tree:['#93c987','#87c07b','#9dce8d','#7fb874'],
    shadow:'#5b6675', shadowO:.2, deck:'#c9d0d8', pier:'#b5bbc2', viaduct:'#d5d9dd', light:['#ffffff',.32], sky:['#9fd0ee','#e6f0f4','#eef0ec'], hill:['#7a7f70',.28],
    text:'#3b4148', halo:'rgba(255,255,255,.92)', roadText:'#55606b', place:'#2b3036', place2:'#5b6168' },
  real: { bg:'#d3cbb8', land:{park:'#8fb56d',grass:'#a7bd7d',golf:'#8fbb6a',fairway:'#7fb35a',green:'#6fa84e',sand:'#d2bd94',farm:'#b9bd80',pitch:'#a3b46f',cemetery:'#9cb47c',edu:'#cdc7ad',med:'#d2c8b8',mil:'#b9bb95',ind:'#c6c1b7',rail:'#b3aa9c',com:'#cfc6b6',res:'#d0c8b5',ped:'#cfc3ae',wood:'#6f9a55',scrub:'#a3aa70'},
    water:'#5d93a3', stream:'#5d93a3', pool:'#4fb6cf',
    road:{hw:'#63666b',main:'#6d7075',mid:'#7d7f82',small:'#94938f',foot:'#b7a98e'}, caseHw:'#c9c3b4', caseMain:'#c5bfb0', caseMid:'#b9b3a4', dash:'#f2efe4',
    rail:'#6c6259', bld:['#e9dfcf','#dcd2c3','#f0e9dc','#dac8b1','#cfd2d1','#e7d2ba','#c9beb0','#f4efe6','#7ea6bf','#b9c3c7','#a8a29a','#8aa9b8','#b87a60','#a96f58'], tree:['#5f8f47','#527f3d','#6f9c50','#48733a'],
    shadow:'#1f2a35', shadowO:.36, deck:'#a9a9a6', pier:'#8f8f8c', viaduct:'#c4c7c8', light:['#fff3de',.46], sky:['#6fb0dd','#e9e2d2','#ded8c9'], hill:['#4a4636',.5],
    text:'#1f2428', halo:'rgba(255,253,246,.9)', roadText:'#ffffff', roadHalo:'rgba(50,52,56,.9)', place:'#1d2226', place2:'#3a4045' },
  night: { bg:'#0d1526', land:{park:'#10291f',grass:'#122a22',golf:'#11301f',fairway:'#143824',green:'#184229',sand:'#1c2130',farm:'#13231f',pitch:'#14352a',cemetery:'#11251f',edu:'#161f36',med:'#1f1e38',mil:'#121d2c',ind:'#141c30',rail:'#161d2e',com:'#1a2139',res:'#101a2e',ped:'#19213a',wood:'#0d241b',scrub:'#10261f'},
    water:'#0c3557', stream:'#0c3557', pool:'#1f7fa6',
    road:{hw:'#e0a050',main:'#c78a45',mid:'#6f5a5c',small:'#3f3f62',foot:'#2f3350'}, caseHw:'#7a4a1c', caseMain:'#6d4420', caseMid:'#2a2740', dash:'rgba(255,240,205,.5)', glow:'#ff8a2a',
    rail:'#4c5a7a', bld:['#1c2745','#202c4c','#19233e','#263252','#2b3657','#54433f','#1f2a48','#2e3a5c','#1e3850','#212e4a','#1b2440','#203650','#4a3839','#5c4a3c'], tree:['#17402f','#143829','#1a4733','#123225'],
    shadow:'#02050c', shadowO:.4, deck:'#7c5a3c', pier:'#3a3f55', viaduct:'#56608a', light:['#c9d6ff',.3], sky:['#070c1a','#27304f','#141d33'], hill:['#000000',.55],
    text:'#e6ebf7', halo:'rgba(8,13,27,.9)', roadText:'#ffe6bd', place:'#ffffff', place2:'#b9c4de' } };
THEMES.satellite = { ...THEMES.real, sat:true, shadowO:0, text:'#ffffff', halo:'rgba(10,14,18,.85)', place:'#ffffff', place2:'#eef2f4' };
const METRO = { purple:'#8a3fa8', aqua:'#1fa3c4', pink:'#e0528e' };
const LAYER_GROUPS = {
  buildings:['building','shadow'], trees:['tree'], icons3d:['landmark'], metro:['metro','metro-tunnel','deck-metro'], traffic:['vehicle'],
  streets:['road-name'], shops:['poi-dot','poi-name'] };

function buildStyle(name, opt = {}) {
  const T = THEMES[name], real = name === 'real', k = ['get','k'], S = 'base', D = 'detail';
  // metres -> pixels, so roads keep their true width when you zoom in
  const m = (mt, min) => ['interpolate',['exponential',2],['zoom'],10,min,13.2,['max',min*1.25,['/',mt,7.9]],20,['/',mt,.0708]];
  const W = ['match',k,'motorway',15,'trunk',13,'primary',11.5,'secondary',9.5,'tertiary',8,['unclassified','residential'],5.8,['living_street','unknown'],4.6,['service','pedestrian','track'],3.8,2];
  const wide = (extra, min) => ['interpolate',['exponential',2],['zoom'],10,['match',k,['motorway','trunk'],2.2+min,'primary',1.5+min,'secondary',1+min,.4+min],14,['max',['match',k,['motorway','trunk','primary'],4+min,['secondary','tertiary'],2.6+min,['residential','unclassified'],1.1+min,.6+min],['/',['+',W,extra],4.53]],20,['/',['+',W,extra],.0708]];
  const hw=['motorway','trunk'], main=['primary','secondary'], mid=['tertiary','unclassified','residential','living_street'], foot=['footway','path','steps','cycleway','track','pedestrian'];
  const rc = (h,p,d,s,f) => ['match',k,hw,h,main,p,mid,d,foot,f,s];
  const sort = ['match',k,hw,9,'primary',8,'secondary',7,'tertiary',6,['residential','unclassified'],4,foot,1,3];
  const big = ['in',k,['literal',[...hw,...main,'tertiary']]];
  const pal = (a, key='c') => ['match',['coalesce',['get',key],0],...a.flatMap((c,i)=>i?[i,c]:[]),a[0]];
  const ex = (id, src, sl, color, x = {}) => ({ id, type:'fill-extrusion', source:src, ...(sl?{'source-layer':sl}:{}), ...(x.filter?{filter:x.filter}:{}), minzoom:x.min||13.4, paint:{ 'fill-extrusion-color':color, 'fill-extrusion-height':['get','h'], 'fill-extrusion-base':['coalesce',['get','b'],0], 'fill-extrusion-opacity':x.o||1, 'fill-extrusion-vertical-gradient':x.vg!==false } });
  const L = [];
  L.push({ id:'bg', type:'background', paint:{'background-color':T.bg} });
  if (T.sat) L.push({ id:'sat', type:'raster', source:'sat', paint:{'raster-fade-duration':0} });
  const o = T.sat ? 0 : 1;
  if (o) {
    L.push({ id:'land', type:'fill', source:S, 'source-layer':'land', paint:{ 'fill-color':['match',k,...Object.entries(T.land).flat(),T.bg], 'fill-antialias':true } });
    L.push({ id:'hill', type:'hillshade', source:'dem2', paint:{ 'hillshade-shadow-color':T.hill[0], 'hillshade-accent-color':T.hill[0], 'hillshade-highlight-color':name==='night'?'#24304d':'#fffbe9', 'hillshade-exaggeration':['interpolate',['linear'],['zoom'],10,T.hill[1],14,T.hill[1]*.8,16.5,T.hill[1]*.25], 'hillshade-illumination-direction':304 } });
    L.push({ id:'water', type:'fill', source:S, 'source-layer':'water', filter:['==',['geometry-type'],'Polygon'], paint:{ 'fill-color':['match',k,'pool',T.pool,T.water] } });
    L.push({ id:'stream', type:'line', source:S, 'source-layer':'water', filter:['==',['geometry-type'],'LineString'], layout:{'line-cap':'round','line-join':'round'}, paint:{ 'line-color':T.stream, 'line-width':['interpolate',['exponential',2],['zoom'],10,['match',k,'river',1.6,.3],14,['match',k,'river',3.5,'canal',2.4,1.1],20,['match',k,'river',150,'canal',130,45]] } });
  }
  L.push({ id:'focus-fill', type:'fill', source:'focus', filter:['==',['geometry-type'],'Polygon'], paint:{'fill-color':'#e8641b','fill-opacity':.16} });
  if (o) {
    if (T.glow) L.push({ id:'glow', type:'line', source:S, 'source-layer':'road', filter:['all',big,['!',['has','tn']]], paint:{ 'line-color':T.glow, 'line-opacity':.34, 'line-blur':['interpolate',['linear'],['zoom'],11,5,16,24,18,44], 'line-width':['interpolate',['linear'],['zoom'],11,8,16,46,18,92] } });
    L.push({ id:'road-case', type:'line', source:S, 'source-layer':'road', minzoom:12, filter:['all',['!',['has','tn']],['!',['in',k,['literal',foot]]]], layout:{'line-cap':'round','line-join':'round','line-sort-key':sort}, paint:{ 'line-color':rc(T.caseHw,T.caseMain,T.caseMid,T.caseMid,T.caseMid), 'line-width':wide(real?3.4:1.5,1.1) } });
    L.push({ id:'road', type:'line', source:S, 'source-layer':'road', filter:['!',['has','tn']], layout:{'line-cap':'round','line-join':'round','line-sort-key':sort}, paint:{ 'line-color':rc(T.road.hw,T.road.main,T.road.mid,T.road.small,T.road.foot), 'line-width':wide(0,0) } });
    L.push({ id:'road-dash', type:'line', source:S, 'source-layer':'road', minzoom:16, filter:['all',big,['!',['has','tn']],['!',['has','lk']]], paint:{ 'line-color':T.dash, 'line-width':['interpolate',['exponential',2],['zoom'],16,.5,20,3.4], 'line-dasharray':[9,12] } });
  } else L.push({ id:'road', type:'line', source:S, 'source-layer':'road', filter:big, paint:{ 'line-color':'#ffffff', 'line-opacity':.28, 'line-width':wide(0,0) } });
  L.push({ id:'rail', type:'line', source:S, 'source-layer':'rail', filter:['==',k,'rail'], paint:{ 'line-color':T.rail, 'line-width':['interpolate',['exponential',2],['zoom'],10,.8,15,1.6,20,34] } });
  L.push({ id:'rail-ties', type:'line', source:S, 'source-layer':'rail', minzoom:14, filter:['==',k,'rail'], paint:{ 'line-color':T.rail, 'line-width':['interpolate',['exponential',2],['zoom'],14,3,20,60], 'line-dasharray':[.12,.5] } });
  L.push({ id:'metro-tunnel', type:'line', source:S, 'source-layer':'rail', filter:['all',['==',k,'metro'],['has','tn']], paint:{ 'line-color':['match',['get','l'],...Object.entries(METRO).flat(),'#888'], 'line-width':['interpolate',['linear'],['zoom'],10,1.6,15,3.4,18,7], 'line-dasharray':[2,1.4], 'line-opacity':.85 } });
  L.push({ id:'metro', type:'line', source:S, 'source-layer':'rail', filter:['all',['==',k,'metro'],['!',['has','tn']]], maxzoom:15.5, paint:{ 'line-color':['match',['get','l'],...Object.entries(METRO).flat(),'#888'], 'line-width':['interpolate',['linear'],['zoom'],10,2,14,3.6] } });
  if (T.shadowO) L.push({ id:'shadow', type:'fill', source:D, 'source-layer':'shadow', minzoom:14, paint:{ 'fill-color':T.shadow, 'fill-antialias':false, 'fill-opacity':['interpolate',['linear'],['zoom'],14,T.shadowO*.6,15.5,T.shadowO] } });
  L.push({ id:'focus-line', type:'line', source:'focus', layout:{'line-join':'round'}, paint:{'line-color':'#e8641b','line-width':4} });
  L.push(ex('deck-metro',S,'deck',['match',k,'viaduct',T.viaduct,'pier',T.pier,...Object.entries(METRO).flat(),T.deck],{min:13.6,filter:['!=',k,'deck']}));
  L.push(ex('deck',S,'deck',T.deck,{min:14.2,filter:['==',k,'deck']}));
  if (!T.sat || opt.sat3d) L.push(ex('building',S,'building',pal(T.bld)));
  if (!T.sat) L.push(ex('tree',D,'tree',pal(T.tree),{min:14.6,vg:false}));
  L.push(ex('landmark','landmarks',null,['get',name==='night'?'cn':'c'],{min:13.2}));
  L.push(ex('vehicle','vehicles',null,name==='night'?['get','cn']:['get','c'],{min:15.4,vg:false}));
  L.push({ id:'road-name', type:'symbol', source:S, 'source-layer':'road', minzoom:13.5, filter:['all',['has','n'],['any',big,['>=',['zoom'],16]]], layout:{ 'symbol-placement':'line', 'text-field':['get','n'], 'text-font':['Regular'], 'text-size':['interpolate',['linear'],['zoom'],13.5,10.5,17,['match',k,[...hw,...main],14.5,11.5]], 'symbol-spacing':420, 'text-max-angle':32, 'symbol-sort-key':['-',10,sort] }, paint:{ 'text-color':T.roadText, 'text-halo-color':T.roadHalo||T.halo, 'text-halo-width':1.5 } });
  const PC = ['match',k,'temple','#d9622b','church','#7a5bb0','mosque','#2f8f63','hospital','#d63c4a','college','#5b6fb8','park','#3c9a4b','mall','#c24a94','hotel','#b8508f','food','#e07a1f','cafe','#a8672c','bank','#4f6d9c','museum','#8a5fae','cinema','#c0463c','fuel','#5c7a94','metro','#1b56a8','train','#444b57','bus','#2c7fb8','busstn','#2c7fb8','sport','#3c9a4b','#66707c'];
  const rank = ['step',['zoom'],1.9,13.6,2.3,14.6,2.8,15.6,3.8,16.4,4.7,17.2,9];
  const pf = ['<',['get','r'],rank];
  L.push({ id:'poi-dot', type:'symbol', source:S, 'source-layer':'poi', minzoom:12.5, filter:pf, layout:{ 'icon-image':['concat','dot|',k], 'icon-size':['interpolate',['linear'],['zoom'],13,.62,17,1], 'symbol-sort-key':['get','r'], 'text-field':['get','n'], 'text-font':['Regular'], 'text-size':['interpolate',['linear'],['zoom'],13,10.5,17,12.5], 'text-anchor':'top', 'text-offset':[0,.85], 'text-max-width':8, 'text-optional':true }, paint:{ 'text-color':T.sat||name==='night'?T.text:PC, 'text-halo-color':T.halo, 'text-halo-width':1.5 } });
  const base = opt.root || '', dem = opt.packed ? 'pune://dem/{z}/{x}/{y}' : base + 'data/dem/{z}/{x}/{y}.png';
  return { version:8, glyphs:opt.packed ? 'pune://fonts/{fontstack}/{range}' : base+'fonts/{fontstack}/{range}.pbf', light:{ anchor:'map', position:[1.4,304,48], color:T.light[0], intensity:T.light[1] },
    sky:{ 'sky-color':T.sky[0], 'horizon-color':T.sky[1], 'fog-color':T.sky[2], 'sky-horizon-blend':.6, 'horizon-fog-blend':.7, 'fog-ground-blend':.55 },
    sources:{
      base:{ type:'vector', tiles:['pune://base/{z}/{x}/{y}'], minzoom:10, maxzoom:14, bounds:[73.62,18.30,74.08,18.75] },
      detail:{ type:'vector', tiles:['pune://detail/{z}/{x}/{y}'], minzoom:14, maxzoom:14, bounds:[73.62,18.30,74.08,18.75] },
      dem:{ type:'raster-dem', tiles:[dem], encoding:'terrarium', tileSize:256, minzoom:9, maxzoom:13, bounds:[73.62,18.30,74.08,18.75] },
      dem2:{ type:'raster-dem', tiles:[dem], encoding:'terrarium', tileSize:256, minzoom:9, maxzoom:13, bounds:[73.62,18.30,74.08,18.75] },
      landmarks:{ type:'geojson', data:opt.landmarks, maxzoom:18, tolerance:.05, buffer:32 },
      vehicles:{ type:'geojson', data:{type:'FeatureCollection',features:[]}, maxzoom:18, tolerance:.01 },
      focus:{ type:'geojson', data:{type:'FeatureCollection',features:[]} },
      ...(T.sat?{ sat:{ type:'raster', tiles:['https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'], tileSize:256, maxzoom:19 } }:{}) },
    layers:L };
}
