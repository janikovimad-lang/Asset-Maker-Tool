// Optional dependency-free helpers. No renderer, scene, GPU or audio policy is selected.
// Look up one bound asset role by binding ID and role name.
export function role(manifest, binding, name) {
  const asset = Object.hasOwn(manifest.assets, binding) ? manifest.assets[binding] : null;
  if (!asset || !Object.hasOwn(asset.roles, name)) throw new Error(`Unknown role: ${binding}/${name}`);
  return asset.roles[name];
}
// Resolve a role URL relative to its Bridge manifest URL.
export function roleURL(manifestURL, spec) {
  return new URL(spec.path.split('/').map(encodeURIComponent).join('/'), manifestURL);
}
// Download a role payload and optionally verify its digest.
export async function fetchRole(manifestURL, spec, { verify = false } = {}) {
  const response = await fetch(roleURL(manifestURL, spec));
  if (!response.ok) throw new Error(`Asset HTTP ${response.status}`);
  const buffer = await response.arrayBuffer();
  if (buffer.byteLength !== spec.bytes) throw new Error('Asset byte count mismatch');
  if (verify) {
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
    const hash = Array.from(digest, x => x.toString(16).padStart(2, '0')).join('');
    if (hash !== spec.sha256) throw new Error('Asset hash mismatch');
  }
  return buffer;
}
// Choose the atlas rectangle at playback time in seconds.
export function atlasFrame(spec, seconds) {
  const n = spec.rects?.length ?? 0, t = spec.timeline;
  if (!n || !t || !Number.isFinite(seconds)) throw new Error('Timed atlas and finite time required');
  if (!['periodic','finite_hold','one_shot'].includes(t.mode)) throw new Error('Unsupported timeline');
  const interval = t.frame_interval_s ?? t.interval_s;
  const times = t.sample_times_s ?? Array.from({length:n}, (_,i)=>i*interval);
  if (times.length !== n || times.some((v,i)=>!Number.isFinite(v) || (i && v<=times[i-1]))) throw new Error('Invalid timeline');
  const duration = t.period_s ?? t.duration_s ?? times[n-1];
  if (t.mode === 'periodic' && !(duration>times[n-1])) throw new Error('Invalid period');
  let time = Math.max(0, seconds);
  if (t.mode === 'periodic') time = ((seconds%duration)+duration)%duration;
  if (t.mode === 'one_shot' && (seconds<0 || seconds>=duration)) return {visible:false,index:0,next:0,mix:0};
  let i=0;
  while (i+1<n && time>=times[i+1]) i++;
  const next = i+1<n ? i+1 : t.mode==='periodic' ? 0 : i;
  const end = next===0 && i===n-1 ? duration : times[next];
  const mix = i===next ? 0 : Math.max(0,Math.min(1,(time-times[i])/(end-times[i])));
  return {visible:true,index:i,next,mix};
}
// Map local UV to texel centres inside a top-left atlas rectangle.
export function atlasUV(spec, index, u, v, {repeat=false}={}) {
  const rect=spec.rects?.[index]?.xywh;
  if (!rect || ![u,v].every(Number.isFinite)) throw new Error('Invalid atlas sample');
  const [x,y,w,h]=rect, [aw,ah]=spec.size_px;
  const uv=q=>repeat ? ((q%1)+1)%1 : Math.max(0,Math.min(1,q));
  // Top-left convention, center-to-center addressing to avoid cross-tile taps.
  return [(x+0.5+uv(u)*(w-1))/aw,(y+0.5+uv(v)*(h-1))/ah];
}
// Recover a physical scalar using the stored offset and scale.
export function decodeScalar(spec, unorm) {
  if (!Number.isFinite(spec.scale) || !Number.isFinite(spec.offset) || !Number.isFinite(unorm)) throw new Error('Scalar decode contract required');
  return spec.offset + unorm*spec.scale;
}
// Convert one sRGB channel to linear light before arithmetic.
export function srgbToLinear(v) { return v<=0.04045 ? v/12.92 : ((v+0.055)/1.055)**2.4; }
// Remap a normalized channel from [0,1] to [-1,1].
export function decodeSigned(v) { return 2*v-1; }
// Choose a texture format from role metadata and graphics API.
export function textureFormat(spec, target) {
  const transfer=spec.intent?.transfer;
  if(spec.format!=='PNG'||spec.bits_per_channel!==8||!['srgb','linear'].includes(transfer)) throw new Error('Explicit decoder/format required; no silent precision loss');
  if(target==='webgpu') return transfer==='srgb'?'rgba8unorm-srgb':'rgba8unorm';
  if(target==='webgl') return transfer==='srgb'?'SRGB8_ALPHA8':'RGBA8';
  throw new Error('Choose webgpu or webgl');
}
// Caller supplies decoded straight, unflipped RGBA8 bytes. No implicit mipmaps or sampler.
function checkedRGBA(spec, rgba, target) {
  const format=textureFormat(spec,target), [width,height]=spec.size_px;
  if(!(rgba instanceof Uint8Array)||rgba.byteLength!==width*height*4) throw new Error('Expected decoded RGBA8 bytes');
  return {format,width,height};
}
// Upload RGBA texture pixels to a WebGL 2 context.
export function uploadWebGL2(gl, spec, rgba) {
  const {format,width,height}=checkedRGBA(spec,rgba,'webgl');
  const texture=gl.createTexture(); if(!texture) throw new Error('Texture allocation failed');
  const previous=gl.getParameter(gl.TEXTURE_BINDING_2D);
  const unpackBuffer=gl.getParameter(gl.PIXEL_UNPACK_BUFFER_BINDING);
  const settings=[gl.UNPACK_ALIGNMENT,gl.UNPACK_ROW_LENGTH,gl.UNPACK_SKIP_PIXELS,gl.UNPACK_SKIP_ROWS,gl.UNPACK_FLIP_Y_WEBGL,gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,gl.UNPACK_COLORSPACE_CONVERSION_WEBGL];
  const values=settings.map(p=>gl.getParameter(p));
  try {
    gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER,null); gl.bindTexture(gl.TEXTURE_2D,texture);
    settings.forEach((p,i)=>gl.pixelStorei(p,i===0?1:i===6?gl.NONE:0));
    gl.texImage2D(gl.TEXTURE_2D,0,gl[format],width,height,0,gl.RGBA,gl.UNSIGNED_BYTE,rgba);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
    return texture;
  } catch(e) { gl.deleteTexture(texture); throw e; }
  finally { settings.forEach((p,i)=>gl.pixelStorei(p,values[i])); gl.bindTexture(gl.TEXTURE_2D,previous); gl.bindBuffer(gl.PIXEL_UNPACK_BUFFER,unpackBuffer); }
}
// Upload RGBA texture pixels to a WebGPU device with usage flags.
export function uploadWebGPU(device, spec, rgba, usage=GPUTextureUsage.TEXTURE_BINDING|GPUTextureUsage.COPY_DST) {
  const {format,width,height}=checkedRGBA(spec,rgba,'webgpu');
  const texture=device.createTexture({size:[width,height,1],format,usage});
  try { device.queue.writeTexture({texture},rgba,{bytesPerRow:width*4,rowsPerImage:height},[width,height,1]); return texture; }
  catch(e) { texture.destroy(); throw e; }
}
// No assumptions about caller's renderer; native browser decoding of 16-bit PNG may lose precision.
// Fetch and parse a Bridge manifest from its URL.
export async function fetchManifest(url) {
  const r=await fetch(url); if(!r.ok) throw new Error(`Manifest HTTP ${r.status}`);
  const m=await r.json(); if(m.schema!==1 || !m.assets) throw new Error('Unsupported AMT manifest'); return m;
}
// Extract texture decoding parameters from role metadata.
export function shaderParameters(spec) {
  const result={}; if(spec.size_px) result.atlas_size_px=spec.size_px;
  if(spec.rects) result.rects_xywh=spec.rects.map(r=>r.xywh);
  for(const key of ['timeline','scale','offset','velocity_scale_m_s','magnitude_unorm_divisor_m_s','linear_gain']) if(key in spec) result[key]=spec[key];
  return result;
}
// Reconstruct one normalized scalar from two linear RG samples.
export function decodePacked16(r,g) {return (r*65280+g*255)/65535;}
// Decode two signed velocity components in metres per second.
export function decodeVelocity(spec,r,g) {return [(2*r-1)*spec.velocity_scale_m_s,(2*g-1)*spec.velocity_scale_m_s];}
// Field exchange: caller decides whether/how to upload; always little-endian on disk.
// Interpret a raw field buffer with its supplied field metadata.
export function decodeField(meta, buffer) {
  const width=meta.dtype==='float64'?8:meta.dtype==='float32'?4:0;
  if(meta.schema!==1 || meta.endianness!=='little'||meta.order!=='C'||!width||!Array.isArray(meta.shape)||meta.shape.length<2||meta.shape.length>4||meta.shape.some(x=>!Number.isSafeInteger(x)||x<=0)) throw new Error('Unsupported field contract');
  const n=meta.shape.reduce((a,b)=>a*b,1);
  if(!Number.isSafeInteger(n)||n>16000000||meta.bytes!==n*width||buffer.byteLength!==meta.bytes) throw new Error('Field size mismatch');
  const values=width===8?new Float64Array(n):new Float32Array(n), view=new DataView(buffer);
  for(let i=0;i<n;i++){ values[i]=width===8?view.getFloat64(i*width,true):view.getFloat32(i*width,true); if(!Number.isFinite(values[i])) throw new Error('Invalid field sample'); }
  return {meta,values};
}
// Fetch field metadata and binary values from a directory URL.
export async function fetchField(directoryURL) {
  const base=new URL(directoryURL); if(!base.pathname.endsWith('/')) base.pathname+='/';
  const metaResponse=await fetch(new URL('field.json',base)),dataResponse=await fetch(new URL('field.bin',base));
  if(!metaResponse.ok||!dataResponse.ok) throw new Error('Field HTTP error');
  const meta=await metaResponse.json(),data=await dataResponse.arrayBuffer();
  const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',data));
  if(Array.from(digest,x=>x.toString(16).padStart(2,'0')).join('')!==meta.sha256) throw new Error('Field hash mismatch');
  return decodeField(meta,data);
}

// No DOM, renderer or engine dependency.
// Unpack binary channels by dtype, byte offset and shape.
export function decodeRuntime(manifest,buffer) {
  const spec=manifest.runtime;
  if(spec?.schema!==1 || spec.bytes!==buffer.byteLength || spec.path!=='runtime.bin')
    throw Error('Invalid runtime payload');
  const types={'<f4':Float32Array,'<u4':Uint32Array,'<i4':Int32Array};
  const little=new Uint8Array(new Uint32Array([1]).buffer)[0]===1;
  function unpack(x) {
    if(Array.isArray(x)) return x.map(unpack);
    if(!x || typeof x!=='object') return x;
    if(!Object.hasOwn(x,'$array'))
      return Object.fromEntries(Object.entries(x).map(([k,v])=>[k,unpack(v)]));
    const {offset,shape}=x;
    if(!Object.hasOwn(types,x.$array)||!Array.isArray(shape)||!shape.every(n=>Number.isSafeInteger(n)&&n>=0)||
       !Number.isSafeInteger(offset)||offset<0||offset%4) throw Error('Invalid channel');
    const count=shape.reduce((a,b)=>a*b,1);
    if(!Number.isSafeInteger(count)||offset+4*count>buffer.byteLength) throw Error('Invalid span');
    const T=types[x.$array];
    if(little) return {shape,values:new T(buffer,offset,count)};
    const view=new DataView(buffer,offset,4*count);
    const get={'<f4':'getFloat32','<i4':'getInt32','<u4':'getUint32'}[x.$array];
    return {shape,values:new T(count).map((_,i)=>view[get](4*i,true))};
  }
  return unpack(spec.data);
}
// Fetch the runtime manifest and decode its typed binary channels.
export async function fetchRuntime(url,options={}) {
  const m=await fetchManifest(url);
  if(m.runtime?.path!=='runtime.bin') throw Error('Missing runtime');
  return decodeRuntime(m,await fetchRole(new URL(url,globalThis.location?.href),m.runtime,options));
}
// Slice particle channels using frame offsets and a frame index.
export function particleFrame(cache,i) {
  const offsets=cache.offsets.values;
  if(!Number.isInteger(i)||i<0||i+1>=offsets.length) throw RangeError('Frame index');
  const a=offsets[i], b=offsets[i+1];
  const result={time:cache.times.values[i],count:b-a};
  for(const [key,c] of Object.entries(cache)) {
    if(key==='times'||key==='offsets') continue;
    const stride=c.shape.slice(1).reduce((x,y)=>x*y,1);
    if(b<a||b>c.shape[0]) throw Error('Frame bounds');
    Object.defineProperty(result,key,{value:c.values.subarray(a*stride,b*stride),enumerable:true});
  }
  return result;
}
// Sample a time track at the requested time in seconds.
export function sampleTrack(track,t) {
  const k=track.keys;
  let lo=0,hi=k.length;
  while(lo<hi){const j=(lo+hi)>>1;if(k[j][0]<=t)lo=j+1;else hi=j;}
  const a=k[Math.max(0,lo-1)], b=k[Math.min(lo,k.length-1)];
  const u=(track.mode==='step'||a===b)?0:(t-a[0])/(b[0]-a[0]);
  const values=a.slice(1).map((x,i)=>x+(b[i+1]-x)*u);
  return values.length===1?values[0]:values;
}
// Select events in the half-open time interval [start, end).
export function eventsBetween(events,start,end) {
  return events.filter(e=>e.time>=start&&e.time<end);
}
// Mix named sound layers using caller-supplied gain overrides.
export function mixLayers(sound,gains={}) {
  const entries=Object.entries(sound.layers);
  const out=new Float32Array(entries[0][1].values.length);
  for(const [name,channel] of entries) {
    const gain=Object.hasOwn(gains,name)?gains[name]:1;
    if(channel.values.length!==out.length) throw Error('Unaligned audio');
    for(let i=0;i<out.length;i++)out[i]+=gain*channel.values[i];
  }
  return out;
}
// Combine existing damage with resisted load and report failure.
export function accumulateDamage(old,load,resistance=1,protect=0) {
  if(![old,load,resistance,protect].every(Number.isFinite)||old<0||old>1||load<0||resistance<=0||protect<0||protect>1)
    throw Error('Damage inputs');
  const value=Math.min(1,old+load*(1-protect)/resistance);
  return {value,broken:old<1&&value===1};
}
// Find connected support components after broken bonds are removed.
export function supportGroups(graph) {
  const adj=new Map(Object.keys(graph.centers).map(id=>[id,[]]));
  const anchors=new Set(graph.anchors.map(String));
  graph.links.forEach(([a,b],i)=>{
    if(graph.damage.values[i]<1){adj.get(String(a)).push(String(b));adj.get(String(b)).push(String(a));}
  });
  const result=[], seen=new Set();
  for(const key of adj.keys()) {
    if(seen.has(key))continue;
    const parts=[],todo=[key];
    while(todo.length){const k=todo.pop();if(seen.has(k))continue;
      seen.add(k);parts.push(k);todo.push(...adj.get(k));}
    result.push({parts,supported:parts.some(k=>anchors.has(k))});
  }
  return result;
}
// Test whether two box interiors overlap beyond contact tolerance.
export function overlap(a,b) {
  return a.low.every((x,i)=>Math.min(a.high[i],b.high[i])-Math.max(x,b.low[i])>1e-8);
}
// Place a box against a selected face with a UV anchor and gap.
export function attach(target,size,face='top',{uv=[.5,.5],gap=0,turn,asset='',parent=''}={}) {
  const sides={top:[1,1,0],bottom:[1,-1,0],left:[0,-1,3],right:[0,1,1],front:[2,1,0],back:[2,-1,2]};
  const inner={floor:'top',ceiling:'bottom',inner_left:'right',inner_right:'left',inner_front:'back',inner_back:'front'};
  const inside=Object.hasOwn(inner,face),side=inside?inner[face]:face;
  if(!Object.hasOwn(sides,side))throw Error('Unknown face');
  const [axis,sign,yaw]=sides[side];turn??=yaw;
  if(!Number.isInteger(turn)||turn<0||turn>3||!Number.isFinite(gap)||gap<0||size.length!==3||
     !size.every(v=>Number.isFinite(v)&&v>0)||uv.length!==2||!uv.every(v=>v>=0&&v<=1)) throw Error('Placement parameters');
  const dims=turn%2?[...size].reverse():size;
  const low=[...target.low],free=low.map((x,i)=>target.high[i]-x-dims[i]);
  (axis===0?[2,1]:axis===1?[0,2]:[0,1]).forEach((i,j)=>{
    if(free[i]<-1e-8)throw Error('Footprint exceeds face');low[i]+=free[i]*uv[j];
  });
  if(inside){
    if(free[axis]+1e-8<gap)throw Error('Outside zone');
    low[axis]+=sign>0?gap:free[axis]-gap;
  } else low[axis]=sign>0?target.high[axis]+gap:low[axis]-gap-dims[axis];
  return {low,high:low.map((x,i)=>x+dims[i]),turn,relation:face,asset,parent};
}
// Search candidate placements within a budget and reject blocked boxes.
export function chooseLayout(tasks,{budget=10000,blocked=[],accept=()=>true}={}) {
  const scene=Object.create(null),keys=Object.keys(tasks);
  let attempts=0,limited=false;
  function visit(i) {
    if(i===keys.length)return !!accept({...scene});
    const k=keys[i];
    for(const box of tasks[k]({...scene})) {
      if(attempts>=budget){limited=true;return false;}
      attempts++;
      if(blocked.some(b=>overlap(box,b))||Object.values(scene).some(b=>overlap(box,b)))continue;
      scene[k]=box;
      if(visit(i+1))return true;
      delete scene[k];if(limited)return false;
    }
    return false;
  }
  return {status:visit(0)?'ok':limited?'budget':'unsatisfied',scene,attempts};
}
// Create a deterministic random stream keyed by seed and name.
export function namedRandom(seed,name) {
  let x=2166136261;
  for(const byte of new TextEncoder().encode(JSON.stringify([String(seed),name])))x=Math.imul(x^byte,16777619);
  return ()=>{x=(Math.imul(x,1664525)+1013904223)>>>0;return x/4294967296;};
}
// Allocate and fill a WebGL buffer from a decoded typed channel.
export function uploadChannelGL(gl,channel,target=gl.ARRAY_BUFFER,usage=gl.STATIC_DRAW) {
  const last=target===gl.ARRAY_BUFFER?gl.ARRAY_BUFFER_BINDING:gl.ELEMENT_ARRAY_BUFFER_BINDING;
  if(target!==gl.ARRAY_BUFFER&&target!==gl.ELEMENT_ARRAY_BUFFER)throw Error('Expected vertex or index buffer');
  const old=gl.getParameter(last),buffer=gl.createBuffer();
  if(!buffer)throw Error('Buffer allocation');
  try{gl.bindBuffer(target,buffer);gl.bufferData(target,channel.values,usage);}
  finally{gl.bindBuffer(target,old);}
  return buffer;
}
// Create a WebGPU buffer for a typed channel with explicit usage.
export function uploadChannelGPU(device,channel,usage) {
  const data=channel.values;
  const b=device.createBuffer({size:Math.max(4,data.byteLength),usage,mappedAtCreation:true});
  new Uint8Array(b.getMappedRange()).set(new Uint8Array(data.buffer,data.byteOffset,data.byteLength));
  b.unmap();return b;
}
// Apply load to bond damage and identify newly broken links.
export function loadBonds(graph,loads) {
  const values=graph.damage.values, cap=graph.capacity.values;
  const next=Array.from(values,(old,i)=>accumulateDamage(old,typeof loads==='number'?loads:loads[i],cap[i]));
  const broken=[];
  next.forEach(({value,broken:failed},i)=>{
    values[i]=value;
    if(failed)broken.push(graph.links[i]);
  });
  return {broken,groups:supportGroups(graph)};
}
// Map a local point into the placed box frame relative to its pivot.
export function localToWorld(box,point,pivot=[0,0,0]) {
  const [x,y,z]=point.map((v,i)=>v-pivot[i]);
  const rotated=[[x,y,z],[z,y,-x],[-x,y,-z],[-z,y,x]][box.turn];
  return rotated.map((v,i)=>v+(box.low[i]+box.high[i])/2);
}
