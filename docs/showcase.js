/* Dependency-free SVG projection: discrete observed planes, never an interpolated surface. */
(() => {
  'use strict';
  const data = JSON.parse(document.getElementById('showcase-data').textContent);
  const $ = id => document.getElementById(id);
  const plot = $('plot'), NS = 'http://www.w3.org/2000/svg';
  const horizons = ['1d', '7d', '30d'];
  const state = {view: '3d', category: 'all', horizon: '7d', bin: 10, yaw: -28, pitch: 24, zoom: 100, intervals: true};
  const pct = x => x == null ? 'unavailable' : `${(x * 100).toFixed(1)}%`;
  const num = x => x.toLocaleString('en-US');
  const slice = (h = state.horizon) => data.slices[h][state.category];
  const el = (name, attrs = {}, text) => {
    const node = document.createElementNS(NS, name);
    Object.entries(attrs).forEach(([k,v]) => node.setAttribute(k, v));
    if (text !== undefined) node.textContent = text;
    return node;
  };
  data.categories.forEach(c => { if (c !== 'all') $('category').add(new Option(c[0].toUpperCase() + c.slice(1), c)); });
  for (let i = 0; i < 20; i++) $('bin').add(new Option(`${i * 5}–${(i + 1) * 5}%`, i));
  $('bin').value = state.bin;
  document.querySelectorAll('.atlas [disabled]').forEach(node => node.disabled = false);
  let svg, project;
  function path(points, attrs = {}) {
    const d = points.map((p,i) => `${i ? 'L' : 'M'}${p[0].toFixed(2)},${p[1].toFixed(2)}`).join(' ');
    svg.append(el('path', {d, fill:'none', stroke:'var(--k-line)', ...attrs}));
  }
  function label(point, text, attrs = {}) {
    svg.append(el('text', {x:point[0], y:point[1], fill:'var(--k-muted)', 'font-size':11, 'text-anchor':'middle', ...attrs}, text));
  }
  function render() {
    const width = Math.max(280, plot.clientWidth), height = plot.clientHeight;
    svg = el('svg', {viewBox:`0 0 ${width} ${height}`, role:'img', 'aria-label':`${state.view === '3d' ? 'Rotatable three-dimensional atlas of discrete 1, 7 and 30-day bins' : 'Two-dimensional calibration detail'}. ${state.category} category. Exact values in the bin selector and table.`, 'aria-describedby':'chart-help'});
    svg.append(el('title', {}, 'Observed calibration bins; no interpolation between horizons'));
    plot.classList.toggle('is-3d', state.view === '3d');
    if (state.view === '3d') {
      const a = state.yaw * Math.PI / 180, e = state.pitch * Math.PI / 180;
      const raw = (x,h,z) => {
        const X=(x-.5)*1.25, Y=(h-1)*.40, Z=(z-.5)*.9;
        return [X*Math.cos(a)-Y*Math.sin(a), -Z*Math.cos(e)+(X*Math.sin(a)+Y*Math.cos(a))*Math.sin(e)];
      };
      const corners=[];
      [0,1].forEach(x=>[0,2].forEach(h=>[0,1].forEach(z=>corners.push(raw(x,h,z)))));
      const spanX=Math.max(...corners.map(p=>p[0]))-Math.min(...corners.map(p=>p[0]));
      const spanY=Math.max(...corners.map(p=>p[1]))-Math.min(...corners.map(p=>p[1]));
      const scale = Math.min((width-115)/spanX, (height-110)/spanY) * state.zoom / 100;
      project = (x, h, z) => {
        const X = (x-.5)*1.25, Y = (h-1)*.40, Z = (z-.5)*.9;
        const rx = X*Math.cos(a)-Y*Math.sin(a), ry = X*Math.sin(a)+Y*Math.cos(a);
        return [width*.49+rx*scale, height*.48+(-Z*Math.cos(e)+ry*Math.sin(e))*scale, ry*Math.cos(e)+Z*Math.sin(e)];
      };
      // Each plane belongs to one observed horizon; the spaces between planes carry no data.
      [2,1,0].forEach(h => {
        const active = horizons[h] === state.horizon;
        const corners = [[0,h,0],[1,h,0],[1,h,1],[0,h,1],[0,h,0]].map(p => project(...p));
        path(corners, {fill:active?'var(--k-accent-soft)':'var(--k-band-1)', 'fill-opacity':active?.22:.4, stroke:active?'var(--k-muted)':'var(--k-line)'});
        [0,.25,.5,.75,1].forEach(t => {
          path([project(t,h,0),project(t,h,1)], {'stroke-opacity':.55});
          path([project(0,h,t),project(1,h,t)], {'stroke-opacity':.55});
        });
        path([project(0,h,0),project(1,h,1)], {stroke:'var(--k-muted)', 'stroke-dasharray':'4 5', 'stroke-width':1.3});
        const hp = project(1,h,0);
        label([hp[0]+15,hp[1]+39], `${(horizons[h]==='1d'?'1 day':horizons[h].replace('d',' days'))}${active?' •':''}`, {'font-weight':active?700:400, 'text-anchor':width<500?'end':'start', fill:'var(--k-ink)'});
      });
      [0,.5,1].forEach(t => {
        const p = project(t,0,0); label([p[0],p[1]+21],`${t*100}%`);
        const q = project(0,0,t); label([q[0]-12,q[1]+4],`${t*100}%`,{'text-anchor':'end'});
      });
      label([width*.5,height-12],'Mean price →   /   discrete horizon planes');
      label([18,35],'YES frequency ↑', {'text-anchor':'start', fill:'var(--k-ink)'});
      const marks = [];
      horizons.forEach((h,j) => slice(h).bins.forEach((b,i) => {
        if (b.n) marks.push({h,j,b,i, point:project(b.price,j,b.freq)});
      }));
      marks.sort((a,b) => b.point[2]-a.point[2]).forEach(m => drawBin(m.b,m.i,m.h,p => project(m.b.price,m.j,p), m.h===state.horizon));
    } else {
      const left=width<500?53:70, right=width-30, top=40, bottom=height-65;
      project = (x,h,z) => [left+x*(right-left),bottom-z*(bottom-top)];
      [0,.25,.5,.75,1].forEach(t => {
        path([project(t,0,0),project(t,0,1)]);
        path([project(0,0,t),project(1,0,t)]);
        const p=project(t,0,0), q=project(0,0,t);
        label([p[0],bottom+22],`${t*100}%`);
        label([left-12,q[1]+4],`${t*100}%`,{'text-anchor':'end'});
      });
      path([project(0,0,0),project(1,0,1)],{stroke:'var(--k-muted)','stroke-dasharray':'5 5','stroke-width':1.5});
      label([width/2,height-15],'Mean market price →');
      label([left,20],'Observed YES frequency ↑',{'text-anchor':'start',fill:'var(--k-ink)'});
      slice().bins.forEach((b,i) => {if (b.n) drawBin(b,i,state.horizon,p => project(b.price,0,p),true);});
    }
    plot.replaceChildren(svg);
  }
  function drawBin(b, i, h, map, active) {
    const selected = h===state.horizon && i===state.bin;
    const point=map(b.freq), radius=Math.min(7, 2.5+Math.sqrt(b.n)/20)+(selected?2:0);
    const ink=active?'var(--k-ink)':'var(--k-muted)';
    if (state.intervals && b.ci95) {
      const low=map(b.ci95[0]), high=map(b.ci95[1]);
      path([low,high],{stroke:ink,'stroke-width':selected?2:1,'stroke-opacity':active?.7:.4});
      [low,high].forEach(p => path([[p[0]-3,p[1]],[p[0]+3,p[1]]],{stroke:ink,'stroke-opacity':.65}));
    }
    const circle=el('circle',{cx:point[0],cy:point[1],r:radius,fill:selected?'var(--k-accent)':active?'var(--k-ink)':'var(--k-bg)',stroke:ink,'stroke-width':selected?2:1.3, 'data-horizon':h, 'data-bin':i});
    circle.append(el('title',{},`${h} · ${pct(b.lo)}–${pct(b.hi)} bin · mean price ${pct(b.price)} · YES ${pct(b.freq)} · 95% CI ${b.ci95?b.ci95.map(pct).join(' to '):'unavailable'} · ${num(b.n)} markets / ${num(b.events)} events`));
    svg.append(circle);
    // A larger transparent target makes thin bins selectable on touch screens.
    const hit=el('circle',{cx:point[0],cy:point[1],r:Math.max(10,radius),fill:'transparent','data-horizon':h,'data-bin':i,style:'cursor:pointer'});
    hit.append(el('title',{},circle.querySelector('title').textContent));
    svg.append(hit);
  }
  function updateDetails() {
    const s=slice(), b=s.bins[state.bin];
    $('sample').textContent=`${num(s.n)} markets · ${num(s.events)} events · selected ${state.horizon.replace('d','-day')} sample`;
    $('scope').textContent=state.horizon==='7d' && state.category==='all' ? 'Primary sample · binned display descriptive' : 'Exploratory slice · no hypothesis verdict';
    const warning = b.events<30 ? ' Sparse bin: fewer than 30 events; interpret cautiously.' : '';
    $('readout').textContent=b.n ? `${pct(b.lo)}–${pct(b.hi)} bin: price ${pct(b.price)} → YES ${pct(b.freq)}. 95% CI ${b.ci95.map(pct).join('–')}; ${num(b.n)} markets / ${num(b.events)} events; ${num(b.valid_draws)} valid resamples.${warning}` : `${pct(b.lo)}–${pct(b.hi)} bin: no observations in this sample. No estimate or interval.`;
    $('table-caption').textContent=`${state.category} · ${state.horizon} · ${num(s.n)} markets / ${num(s.events)} events · descriptive observed bins; pointwise 95% event-bootstrap intervals`;
    $('table-body').replaceChildren(...s.bins.map(b => {
      const row=document.createElement('tr');
      [`${pct(b.lo)}–${pct(b.hi)}`,num(b.n),num(b.events),b.n?pct(b.price):'—',b.n?pct(b.freq):'—',b.ci95?b.ci95.map(pct).join('–'):'—'].forEach(value => {const td=document.createElement('td'); td.textContent=value; row.append(td);});
      return row;
    }));
    $('horizon-samples').replaceChildren(...horizons.map(h=>{
      const item=document.createElement('span'), d=slice(h);
      item.textContent=`${h}: ${num(d.n)} markets / ${num(d.events)} events`;
      if(h===state.horizon)item.className='selected-sample';
      return item;
    }));
    $('camera').hidden=state.view==='2d';
    $('view3').setAttribute('aria-pressed',state.view==='3d');
    $('view2').setAttribute('aria-pressed',state.view==='2d');
  }
  const refresh=() => {updateDetails();render();};
  $('view3').onclick=() => {state.view='3d'; refresh();};
  $('view2').onclick=() => {state.view='2d'; refresh();};
  ['category','horizon'].forEach(key => $(key).onchange=() => {state[key]=$(key).value;refresh();});
  $('bin').onchange=() => {state.bin=Number($('bin').value);refresh();};
  $('intervals').onchange=() => {state.intervals=$('intervals').checked;render();};
  ['yaw','pitch','zoom'].forEach(key => $(key).oninput=() => {state[key]=Number($(key).value);render();});
  $('reset').onclick=() => {Object.assign(state,{yaw:-28,pitch:24,zoom:100}); ['yaw','pitch','zoom'].forEach(k=>$(k).value=state[k]); render();};
  let drag=null;
  plot.addEventListener('pointerdown',e => {
    if (state.view!=='3d' || e.button!==0) return;
    drag={x:e.clientX,y:e.clientY,yaw:state.yaw,pitch:state.pitch,moved:false};
    plot.setPointerCapture(e.pointerId);
  });
  plot.addEventListener('pointermove',e => {
    if (!drag) return;
    const dx=e.clientX-drag.x, dy=e.clientY-drag.y;
    if (Math.abs(dx)+Math.abs(dy)<5) return;
    drag.moved=true;
    state.yaw=Math.max(-85,Math.min(85,drag.yaw+dx*.3));
    state.pitch=Math.max(5,Math.min(65,drag.pitch-dy*.2));
    $('yaw').value=state.yaw; $('pitch').value=state.pitch;
    render();
  });
  function selectPoint(e) {
    const node=document.elementFromPoint(e.clientX,e.clientY)?.closest('[data-bin]');
    if (!node) return;
    state.bin=Number(node.dataset.bin);state.horizon=node.dataset.horizon;
    $('bin').value=state.bin; $('horizon').value=state.horizon;refresh();
  }
  plot.addEventListener('pointerup',e => {const moved=drag?.moved;drag=null;if(!moved)selectPoint(e);});
  plot.addEventListener('pointercancel',()=>{drag=null;});
  new ResizeObserver(render).observe(plot);
  refresh();
})();
