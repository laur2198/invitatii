/* global IntersectionObserver */
const albumDataEl = document.getElementById('album-data');
const mediaDataEl = document.getElementById('media-data');
const previewFlag = document.body.dataset.preview === '1';
const messageEndpoint = document.body.dataset.messageEndpoint || '';
const accessEndpoint = document.body.dataset.accessEndpoint || '';
const mediaEndpoint = document.body.dataset.mediaEndpoint || '';
const uploadEndpoint = document.body.dataset.uploadEndpoint || '';
const initialPage = parseInt(document.body.dataset.initialPage || '0', 10);
const initialHasMore = document.body.dataset.initialHasMore === '1';
const ALBUM = albumDataEl ? JSON.parse(albumDataEl.textContent) : {};
let MEDIA = mediaDataEl ? JSON.parse(mediaDataEl.textContent) : [];
let PREFETCHED_MEDIA = Array.isArray(MEDIA) ? MEDIA.slice() : [];

const PUBLIC_ALBUM_LINK = location.href.replace(/[#?].*$/, '');
const IS_PREVIEW = previewFlag;

(function initHero(){
  const cover = document.getElementById('albumCover');
  const title = document.getElementById('albumTitle');
  const dateEl = document.getElementById('albumDate');
  const locationEl = document.getElementById('albumLocation');
  const visEl = document.getElementById('albumVisibility');
  if(cover && ALBUM.cover_url) cover.src = ALBUM.cover_url;
  if(title && ALBUM.title) title.textContent = ALBUM.title;
  if(dateEl && ALBUM.event_date){
    const d = new Date(ALBUM.event_date);
    dateEl.textContent = d.toLocaleDateString('ro-RO',{day:'2-digit',month:'long',year:'numeric'});
  }
  if(locationEl && ALBUM.location){ locationEl.textContent = ALBUM.location; }
  if(visEl && ALBUM.visibility){
    visEl.textContent = ALBUM.visibility === 'public' ? 'Public' : 'Privat — acces prin link';
  }
})();

const guestNotice = document.getElementById('guestNotice');
const guestMsgText = document.getElementById('guestMsgText');
const guestMsgToggle = document.getElementById('guestMsgToggle');
const MSG_STORAGE_KEY = `nysa_msg_hidden_${ALBUM.slug_public || ''}`;
const MSG_VALUE_KEY = `nysa_album_message_${ALBUM.slug_public || ''}`;

function getCookie(name){
  const cookies = document.cookie ? document.cookie.split(';') : [];
  for(let i=0;i<cookies.length;i+=1){
    const part = cookies[i].trim();
    if(!part) continue;
    const eqIndex = part.indexOf('=');
    if(eqIndex === -1){
      if(part === name){
        return '';
      }
      continue;
    }
    const key = part.slice(0, eqIndex).trim();
    if(key === name){
      return decodeURIComponent(part.slice(eqIndex + 1));
    }
  }
  return null;
}

function showToast(msg){
  const toastEl = document.getElementById('toast');
  if(!toastEl) return;
  toastEl.textContent = msg;
  toastEl.classList.add('show');
  setTimeout(()=>toastEl.classList.remove('show'), 1400);
}

function initGuestMessage(){
  if(!guestNotice || !guestMsgText) return;
  let message = ALBUM.guest_message || '';
  try{
    const saved = localStorage.getItem(MSG_VALUE_KEY);
    if(saved) message = saved;
  }catch(_e){}
  if(!message) return;
  guestMsgText.textContent = message;
  guestNotice.hidden = false;
  if(ALBUM.guest_message_variant === 'important'){
    guestNotice.classList.add('notice--important');
  }
  const hidden = localStorage.getItem(MSG_STORAGE_KEY) === '1';
  if(hidden){
    guestMsgText.style.display='none';
    guestMsgToggle.textContent='Arată mesajul';
    guestMsgToggle.setAttribute('aria-expanded','false');
  } else {
    guestMsgToggle.textContent='Ascunde mesajul';
    guestMsgToggle.setAttribute('aria-expanded','true');
  }
  guestMsgToggle?.addEventListener('click', ()=>{
    const isHidden = guestMsgText.style.display==='none';
    if(isHidden){
      guestMsgText.style.display='';
      guestMsgToggle.textContent='Ascunde mesajul';
      guestMsgToggle.setAttribute('aria-expanded','true');
      localStorage.setItem(MSG_STORAGE_KEY,'0');
    } else {
      guestMsgText.style.display='none';
      guestMsgToggle.textContent='Arată mesajul';
      guestMsgToggle.setAttribute('aria-expanded','false');
      localStorage.setItem(MSG_STORAGE_KEY,'1');
    }
  });
}
initGuestMessage();

const editor = document.getElementById('guestMsgEditor');
const input = document.getElementById('guestMsgInput');
const btnEdit = document.getElementById('guestMsgEdit');
const btnCancel = document.getElementById('guestMsgCancel');
const btnSave = document.getElementById('guestMsgSave');

function openEditor(){ if(editor){ input.value = (ALBUM.guest_message||''); editor.hidden=false; } }
function closeEditor(){ if(editor){ editor.hidden=true; } }

async function postGuestMessageToAPI(text){
  if(!messageEndpoint){
    throw new Error('Functia de salvare nu este disponibila in modul public.');
  }
  const resp = await fetch(messageEndpoint, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Requested-With': 'XMLHttpRequest',
      'X-CSRFToken': getCookie('csrftoken') || '',
    },
    body: JSON.stringify({message: text}),
  });
  let data = {};
  try{
    data = await resp.json();
  }catch(_e){}
  if(!resp.ok){
    throw new Error(data.error || 'Nu s-a putut salva mesajul.');
  }
  return data;
}


if(btnEdit){
  if(ALBUM.can_edit_message){
    btnEdit.style.display='inline-flex';
    btnEdit.addEventListener('click', ()=> openEditor());
  }else{
    btnEdit.style.display='none';
  }
}
btnCancel?.addEventListener('click', ()=> closeEditor());
btnSave?.addEventListener('click', async ()=>{
  const text = input.value.trim();
  if(text.length===0){ showToast('Mesajul este gol.'); return; }
  if(text.length>280){ showToast('Maxim 280 caractere.'); return; }
  try{
    const res = await postGuestMessageToAPI(text);
    const saved = res && typeof res.message === 'string' ? res.message : text;
    ALBUM.guest_message = saved;
    guestMsgText.textContent = saved;
    localStorage.setItem(MSG_VALUE_KEY, saved);
    showToast('Mesaj salvat.');
    closeEditor();
    guestNotice.hidden = false;
  }catch(err){
    const msg = err && err.message ? err.message : 'Nu s-a putut salva. Incearca din nou.';
    showToast(msg);
  }
});


const grid = document.getElementById('grid');
const stateEl = document.getElementById('state');
const toastEl = document.getElementById('toast');
const sentinel = document.getElementById('sentinel');
const backTop = document.getElementById('backTop');
const guestUploadBar = document.getElementById('guestUploadBar');
const uploadBtn = document.getElementById('uploadBtn');
const uploadModal = document.getElementById('uploadModal');
const uploadClose = document.getElementById('uploadClose');
const uploadCancel = document.getElementById('uploadCancel');
const uploadSend = document.getElementById('uploadSend');
const drop = document.getElementById('drop');
const fileInput = document.getElementById('fileInput');
const fileList = document.getElementById('fileList');
const gdpr = document.getElementById('gdpr');

let slideInterval = null;
let lbIndex = 0;
let page = 0;
const PAGE_SIZE = 16;
let hasMore = true;
const USING_API = mediaEndpoint.length > 0;
const ACCESS_STATES = { ALLOWED:'ALLOWED', MISSING_TOKEN:'MISSING_TOKEN', INVALID:'INVALID', RSVP_NO:'RSVP_NO', NOT_PRESENT:'NOT_PRESENT' };
const MAX_FILES = 10;
const MAX_SIZE = 25 * 1024 * 1024;
const ALLOWED_TYPES = ['image/jpeg','image/png','image/webp','image/heic','image/heif','video/mp4'];
let loading = false;
let currentItems = [];

function getFavorites(){ try{ return JSON.parse(localStorage.getItem('nysa_favs')||'[]'); }catch(_e){ return []; } }
function setFavorites(ids){ localStorage.setItem('nysa_favs', JSON.stringify(ids)); }
function toggleFav(id){ const favs = new Set(getFavorites()); favs.has(id)?favs.delete(id):favs.add(id); setFavorites([...favs]); return favs.has(id); }
function isFav(id){ return new Set(getFavorites()).has(id); }

let imgObserver;
function mountLazyObserver(){
  imgObserver?.disconnect();
  imgObserver = new IntersectionObserver((entries)=>{
    entries.forEach(e=>{
      if(e.isIntersecting){
        const img=e.target;
        img.src=img.dataset.src;
        img.addEventListener('load',()=>img.classList.add('is-ready'),{once:true});
        imgObserver.unobserve(img);
      }
    });
  },{rootMargin:'200px'});
}

function createCard(mediaItem, idx){
  const card = document.createElement('figure');
  card.className='card';
  card.dataset.id=mediaItem.id;
  card.dataset.idx=idx;
  const img = document.createElement('img');
  img.loading='lazy';
  img.alt=mediaItem.caption||' ';
  img.dataset.src=mediaItem.url_web;
  card.appendChild(img);

  const overlay = document.createElement('div');
  overlay.className='overlay';
  const pillL = document.createElement('div');
  pillL.className='pill';
  pillL.textContent = mediaItem.caption||' ';
  const pillR = document.createElement('div');
  pillR.className='pill';
  pillR.textContent = `${mediaItem.likes_count || 0} <3`;
  overlay.append(pillL, pillR);

  const actions = document.createElement('div');
  actions.className='actions';
  const likeBtn = document.createElement('button');
  likeBtn.className='icon-btn';
  likeBtn.setAttribute('aria-pressed', isFav(mediaItem.id));
  likeBtn.textContent='<3';
  likeBtn.addEventListener('click', (e)=>{
    e.stopPropagation();
    const active = toggleFav(mediaItem.id);
    likeBtn.setAttribute('aria-pressed', active);
    showToast(active?'Adaugat la favorite':'Eliminat din favorite');
  });
  const dl = document.createElement('a');
  dl.className='icon-btn';
  dl.href=mediaItem.url_web;
  dl.setAttribute('download','');
  dl.textContent='DL';
  actions.append(likeBtn, dl);

  card.append(overlay, actions);
  card.addEventListener('click', ()=>openLightbox(idx, currentItems));
  return card;
}

function renderSkeletons(n=6){
  if(!grid) return;
  const frag = document.createDocumentFragment();
  for(let i=0;i<n;i++){
    const sk = document.createElement('div');
    sk.className='skeleton';
    frag.appendChild(sk);
  }
  grid.appendChild(frag);
}
function clearSkeletons(){ grid?.querySelectorAll('.skeleton').forEach(el=>el.remove()); }

function appendItems(items){
  if(!grid) return;
  const startIdx = currentItems.length;
  currentItems = currentItems.concat(items);
  const frag = document.createDocumentFragment();
  items.forEach((m,i)=> frag.appendChild(createCard(m, startIdx + i)));
  grid.appendChild(frag);
  mountLazyObserver();
  grid.querySelectorAll('img[data-src]').forEach(img=> imgObserver.observe(img));
}

async function loadNextPage(){
  if(loading) return;
  if(!grid) return;
  if(USING_API){
    if(page > 0 && !hasMore) return;
    const nextPage = page + 1;
    if(nextPage === 1 && PREFETCHED_MEDIA.length){
      appendItems(PREFETCHED_MEDIA);
      PREFETCHED_MEDIA = [];
      page = nextPage;
      hasMore = initialHasMore;
      return;
    }
    loading = true;
    renderSkeletons(6);
    try{
      const connector = mediaEndpoint.includes('?') ? '&' : '?';
      const resp = await fetch(`${mediaEndpoint}${connector}page=${nextPage}`, {
        headers:{'X-Requested-With':'XMLHttpRequest'},
      });
      const data = await resp.json();
      clearSkeletons();
      if(!resp.ok){
        throw new Error((data && data.error) || 'Nu s-a putut incarca galeria.');
      }
      const items = Array.isArray(data.items) ? data.items : [];
      if(items.length){
        appendItems(items);
        page = nextPage;
        hasMore = Boolean(data.has_next);
      } else {
        hasMore = false;
        if(page === 0 && stateEl){
          stateEl.hidden = false;
          stateEl.textContent = 'Nu sunt inca fotografii publice. Revino dupa eveniment.';
        }
      }
    }catch(err){
      clearSkeletons();
      if(stateEl){
        stateEl.hidden = false;
        stateEl.textContent = err && err.message ? err.message : 'Nu s-a putut incarca galeria.';
      }
    }finally{
      loading = false;
    }
    return;
  }
  if(page > 0 && !hasMore) return;
  loading = true;
  const start = page * PAGE_SIZE;
  const end = start + PAGE_SIZE;
  const batch = PREFETCHED_MEDIA.slice(start, end);
  if(batch.length){
    appendItems(batch);
    page++;
    if(end >= PREFETCHED_MEDIA.length){
      hasMore = false;
    }
  } else if(page === 0 && stateEl){
    stateEl.hidden = false;
    stateEl.textContent = 'Nu sunt inca fotografii publice. Revino dupa eveniment.';
  }
  loading = false;
}

const lb = document.getElementById('lightbox');
const lbImg = document.getElementById('lbImg');
const lbCounter = document.getElementById('lbCounter');
const lbInfo = document.getElementById('lbInfo');
const lbLike = document.getElementById('lbLike');
const lbDownload = document.getElementById('lbDownload');
const lbPrev = document.getElementById('lbPrev');
const lbNext = document.getElementById('lbNext');
const lbClose = document.getElementById('lbClose');
const lbPlay = document.getElementById('lbPlay');
let lbItems = [];

function openLightbox(startIdx, items){
  if(!lb) return;
  lbItems = items;
  lbIndex = startIdx;
  lb.classList.add('open');
  lb.setAttribute('aria-hidden','false');
  const focusables = lb.querySelectorAll('button, a');
  const first = focusables[0];
  const last = focusables[focusables.length-1];
  const trap = (e)=>{
    if(e.key!=='Tab') return;
    if(e.shiftKey && document.activeElement===first){
      e.preventDefault();
      last.focus();
    }else if(!e.shiftKey && document.activeElement===last){
      e.preventDefault();
      first.focus();
    }
  };
  lb._trap = trap;
  document.addEventListener('keydown', trap);
  first?.focus();
  updateLightbox();
}

function closeLightbox(){
  if(!lb) return;
  lb.classList.remove('open');
  lb.setAttribute('aria-hidden','true');
  stopSlide();
  if(lb._trap){
    document.removeEventListener('keydown', lb._trap);
    lb._trap = null;
  }
}

function updateLightbox(){
  if(!lbItems.length) return;
  const mediaItem = lbItems[lbIndex];
  if(!mediaItem) return;
  lbImg.src = mediaItem.url_retina || mediaItem.url_web;
  lbImg.alt = mediaItem.caption || 'Fotografie';
  lbCounter.textContent = `${lbIndex+1} / ${lbItems.length}`;
  lbInfo.textContent = (mediaItem.caption || '') + (mediaItem.tags ? ` - #${mediaItem.tags}` : '');
  lbDownload.href = mediaItem.url_web;
  lbLike.onclick = ()=>{
    const active = toggleFav(mediaItem.id);
    showToast(active?'Adăugat la favorite':'Eliminat din favorite');
  };
}
function next(){ lbIndex = (lbIndex+1)%lbItems.length; updateLightbox(); }
function prev(){ lbIndex = (lbIndex-1+lbItems.length)%lbItems.length; updateLightbox(); }
function startSlide(){ stopSlide(); lbPlay.textContent = 'Stop'; slideInterval = setInterval(next, 2500); }
function stopSlide(){ if(slideInterval){ clearInterval(slideInterval); slideInterval=null; lbPlay.textContent = 'Slide'; } }

lbNext?.addEventListener('click', next);
lbPrev?.addEventListener('click', prev);
lbClose?.addEventListener('click', closeLightbox);
lbPlay?.addEventListener('click', ()=> slideInterval?stopSlide():startSlide());
lb?.addEventListener('click', (e)=>{ if(e.target===lb) closeLightbox(); });
window.addEventListener('keydown', (e)=>{
  if(lb && lb.classList.contains('open')){
    if(e.key==='Escape') closeLightbox();
    if(e.key==='ArrowRight') next();
    if(e.key==='ArrowLeft') prev();
  }
});

const copyLinkBtn = document.getElementById('copyLinkBtn');
copyLinkBtn?.addEventListener('click', async ()=>{
  try{
    await navigator.clipboard.writeText(PUBLIC_ALBUM_LINK);
    showToast('Link copiat in clipboard.');
  }catch(_e){
    showToast('Nu s-a putut copia linkul.');
  }
});

document.getElementById('downloadZipBtn')?.addEventListener('click', ()=> showToast('Functie in curand: arhiva web-size'));

const sentinelObserver = new IntersectionObserver((entries)=>{
  entries.forEach(e=>{ if(e.isIntersecting){ loadNextPage(); } });
});
if(sentinel) sentinelObserver.observe(sentinel);

window.addEventListener('scroll', ()=>{ if(backTop){ backTop.style.display = window.scrollY > 600 ? 'inline-flex' : 'none'; }});
backTop?.addEventListener('click', ()=> window.scrollTo({top:0, behavior:'smooth'}));

grid?.addEventListener('contextmenu', (e)=>{
  if(e.target.tagName==='IMG'){
    e.preventDefault();
    showToast('Descarcati folosind sageata DL sau din lightbox.');
  }
});

let queue = [];
function openUpload(){ uploadModal?.classList.add('open'); uploadModal?.setAttribute('aria-hidden','false'); }
function closeUpload(){ uploadModal?.classList.remove('open'); uploadModal?.setAttribute('aria-hidden','true'); }
function human(size){
  if(size>1024*1024) return (size/1024/1024).toFixed(1)+' MB';
  if(size>1024) return (size/1024).toFixed(0)+' KB';
  return size+' B';
}
function addFiles(files){
  for(const f of files){
    if(queue.length>=MAX_FILES){ showToast('Ai atins limita de 10 fisiere.'); break; }
    if(!ALLOWED_TYPES.includes(f.type)){ showToast('Format neacceptat: '+f.type); continue; }
    if(f.size>MAX_SIZE){ showToast(`Fisier prea mare (${human(f.size)}). Max 25MB.`); continue; }
    const id = Math.random().toString(36).slice(2,9);
    queue.push({id, file:f, status:'queued'});
  }
  renderQueue();
}
function renderQueue(){
  if(!fileList) return;
  fileList.innerHTML='';
  queue.forEach(item=>{
    const row = document.createElement('div');
    row.className='file';
    row.dataset.id=item.id;
    const thumb = document.createElement('div');
    thumb.style.width='48px'; thumb.style.height='48px'; thumb.style.borderRadius='8px'; thumb.style.background='#eee';
    if(item.file.type.startsWith('image/')){
      const img = document.createElement('img');
      img.style.width='48px';
      img.style.height='48px';
      img.style.objectFit='cover';
      img.style.borderRadius='8px';
      img.src = URL.createObjectURL(item.file);
      thumb.appendChild(img);
    }
    const info = document.createElement('div');
    info.innerHTML = `<div>${item.file.name}</div><div class="muted">${human(item.file.size)}</div>`;
    const right = document.createElement('div');
    const remove = document.createElement('button');
    remove.className='x';
    remove.textContent='x';
    remove.onclick=()=>{
      queue = queue.filter(q=>q.id!==item.id);
      renderQueue();
    };
    right.appendChild(remove);

    const prog = document.createElement('div');
    prog.className='progress';
    prog.innerHTML='<div class="bar"></div>';

    row.append(thumb, info, right, prog);
    fileList.appendChild(row);
  });
}

function wireDnD(){
  if(!drop || !fileInput) return;
  ['dragenter','dragover'].forEach(ev=>{
    drop.addEventListener(ev, e=>{
      e.preventDefault();
      drop.classList.add('drag');
    });
  });
  ['dragleave','drop'].forEach(ev=>{
    drop.addEventListener(ev, e=>{
      e.preventDefault();
      drop.classList.remove('drag');
    });
  });
  drop.addEventListener('drop', e=> addFiles(e.dataTransfer.files||[]));
  fileInput.addEventListener('change', e=> addFiles(e.target.files||[]));
}

async function uploadAll(){
  if(!uploadEndpoint){ showToast('Incarcarea este disponibila doar gazdelor.'); return; }
  if(!gdpr?.checked){ showToast('Bifeaza acordul GDPR.'); return; }
  if(queue.length===0){ showToast('Nu ai selectat fisiere.'); return; }
  uploadSend.disabled = true;
  try{
    const form = new FormData();
    queue.forEach(item=> form.append('files', item.file, item.file.name));
    const resp = await fetch(uploadEndpoint, {
      method:'POST',
      headers:{
        'X-CSRFToken': getCookie('csrftoken') || '',
        'X-Requested-With':'XMLHttpRequest',
      },
      body: form,
    });
    let data = {};
    try{
      data = await resp.json();
    }catch(_e){}
    if(!resp.ok){
      const message = (data && data.error) || (Array.isArray(data?.errors) && data.errors[0]) || 'Incarcarea a esuat.';
      showToast(message);
      return;
    }
    if(Array.isArray(data?.errors) && data.errors.length){
      showToast(data.errors[0]);
    }
    if(Array.isArray(data?.items) && data.items.length){
      queue = [];
      renderQueue();
      closeUpload();
      showToast('Fisiere incarcate. Actualizam galeria...');
      if(grid){
        grid.innerHTML = '';
      }
      currentItems = [];
      page = 0;
      hasMore = true;
      PREFETCHED_MEDIA = [];
      await loadNextPage();
    } else {
      showToast('Nu s-a incarcat niciun fisier.');
    }
  }catch(err){
    showToast(err && err.message ? err.message : 'Incarcarea a esuat.');
  }finally{
    uploadSend.disabled = false;
  }
}



if(uploadEndpoint && guestUploadBar){
  guestUploadBar.hidden=false;
}
uploadBtn?.addEventListener('click', openUpload);
uploadClose?.addEventListener('click', closeUpload);
uploadCancel?.addEventListener('click', closeUpload);
uploadSend?.addEventListener('click', uploadAll);
wireDnD();

const gate = document.getElementById('accessGate');
const gateMsg = document.getElementById('gateMsg');
const gateRetry = document.getElementById('gateRetry');
const gateClose = document.getElementById('gateClose');

gateRetry?.addEventListener('click', ()=> ensureAccess(true));
gateClose?.addEventListener('click', ()=>{
  gate?.classList.remove('open');
  gate?.setAttribute('aria-hidden','true');
});

function getToken(){
  const m = location.search.match(/(?:\\?|&)token=([^&]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

async function validateAccessOnServer(token){
  if(IS_PREVIEW){
    return {status:ACCESS_STATES.ALLOWED, can_upload:true};
  }
  if(!accessEndpoint){
    return {status:ACCESS_STATES.ALLOWED};
  }
  const payload = {token: token || ''};
  try{
    const resp = await fetch(accessEndpoint, {
      method:'POST',
      headers:{
        'Content-Type':'application/json',
        'X-Requested-With':'XMLHttpRequest',
        'X-CSRFToken': getCookie('csrftoken') || '',
      },
      body: JSON.stringify(payload),
    });
    let data = {};
    try{ data = await resp.json(); }catch(_e){}
    if(!resp.ok){
      throw new Error(data?.error || 'Nu s-a putut verifica accesul.');
    }
    if(!data || typeof data.status !== 'string'){
      return {status:ACCESS_STATES.INVALID};
    }
    return data;
  }catch(err){
    return {
      status: ACCESS_STATES.INVALID,
      error: err && err.message ? err.message : 'Nu s-a putut verifica accesul.',
      can_upload: false,
    };
  }
}

async function ensureAccess(force=false){
  if(IS_PREVIEW) return true;
  if(!gate) return true;
  if(!force && sessionStorage.getItem(`nysa_access_${ALBUM.slug_public}`)==='ok'){
    return true;
  }
  const token = getToken();
  const res = await validateAccessOnServer(token);
  if(res.status === ACCESS_STATES.ALLOWED){
    gate.classList.remove('open');
    gate.setAttribute('aria-hidden','true');
    sessionStorage.setItem(`nysa_access_${ALBUM.slug_public}`,'ok');
    if(guestUploadBar && typeof res.can_upload === 'boolean'){
      guestUploadBar.hidden = !(res.can_upload && uploadEndpoint);
    }
    return true;
  }
  if(guestUploadBar){
    guestUploadBar.hidden = true;
  }
  if(res.error){
    gateMsg.textContent = res.error;
  } else {
    switch(res.status){
      case ACCESS_STATES.MISSING_TOKEN:
        gateMsg.textContent = 'Lipseste tokenul de acces. Deschide galeria din linkul din invitatie.';
        break;
      case ACCESS_STATES.RSVP_NO:
        gateMsg.textContent = 'Accesul este disponibil doar invitatilor care au raspuns \"DA\" la invitatie.';
        break;
      case ACCESS_STATES.NOT_PRESENT:
        gateMsg.textContent = 'Accesul se activeaza dupa check-in la eveniment. Scaneaza codul QR la intrare.';
        break;
      default:
        gateMsg.textContent = 'Link sau token invalid. Verifica invitatie sau cere un link nou gazdelor.';
        break;
    }
  }
  gate.classList.add('open');
  gate.setAttribute('aria-hidden','false');
  return false;
}

async function init(){
  if(stateEl){
    stateEl.hidden=false;
    stateEl.textContent='Se incarca fotografiile...';
  }
  const ok = await ensureAccess();
  if(!ok){
    if(stateEl){
      stateEl.hidden=false;
      stateEl.textContent='Acces restrictionat. Deschide linkul din invitatie.';
    }
    return;
  }
  if(typeof MEDIA === 'string'){
    try{ MEDIA = JSON.parse(MEDIA); }catch(_e){ MEDIA = []; }
  }
  PREFETCHED_MEDIA = Array.isArray(MEDIA) ? MEDIA.slice() : [];
  if(USING_API){
    hasMore = initialPage > 0 ? initialHasMore : true;
  } else {
    hasMore = PREFETCHED_MEDIA.length > PAGE_SIZE;
  }
  await loadNextPage();
}



if(backTop){
  backTop.addEventListener('click', ()=> window.scrollTo({top:0, behavior:'smooth'}));
}

window.addEventListener('scroll', ()=>{
  if(backTop){
    backTop.style.display = window.scrollY > 600 ? 'inline-flex' : 'none';
  }
});

if(uploadEndpoint && guestUploadBar){
  guestUploadBar.hidden = false;
}

init();


















