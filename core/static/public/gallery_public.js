/* =========================================================
   gallery_public.js — Fiori Uniti Public Gallery
   Faza 4: upload guest, guestbook, cerere stergere, bottom sheet
   ========================================================= */

/* global IntersectionObserver */
const albumDataEl = document.getElementById('album-data');
const mediaDataEl = document.getElementById('media-data');
const previewFlag = document.body.dataset.preview === '1';
const messageEndpoint        = document.body.dataset.messageEndpoint || '';
const accessEndpoint         = document.body.dataset.accessEndpoint || '';
const mediaEndpoint          = document.body.dataset.mediaEndpoint || '';
const uploadEndpoint         = document.body.dataset.uploadEndpoint || '';         // owner only
const guestUploadEndpoint    = document.body.dataset.guestUploadEndpoint || '';   // guest cu token
const uploadDirectEndpoint   = document.body.dataset.uploadDirectEndpoint || '';  // S8: direct în R2 (gol local)
const joinEndpoint           = document.body.dataset.joinEndpoint || '';          // B92: intrare cu codul QR
const guestbookEndpoint      = document.body.dataset.guestbookEndpoint || '';
const cerereStergereEndpoint = document.body.dataset.cerereStergereEndpoint || '';
const initialPage    = parseInt(document.body.dataset.initialPage || '0', 10);
const initialHasMore = document.body.dataset.initialHasMore === '1';
const ALBUM  = albumDataEl ? (function(){ try{ return JSON.parse(albumDataEl.textContent); }catch(_e){ return {}; } })() : {};
let   MEDIA  = mediaDataEl ? (function(){ try{ return JSON.parse(mediaDataEl.textContent); }catch(_e){ return []; } })() : [];
let   PREFETCHED_MEDIA = Array.isArray(MEDIA) ? MEDIA.slice() : [];

const PUBLIC_ALBUM_LINK = location.href.replace(/[#?].*$/, '');
const IS_PREVIEW = previewFlag;

// ---------- Stare acces ----------
let ACCESS_STATE  = null;   // 'ALLOWED' | altceva
let CAN_UPLOAD    = false;  // guest are drept upload
let GUEST_TOKEN   = null;   // token din URL
let HAS_TOKEN     = false;  // B92: browserul are un token (din URL, cookie-ul de la QR sau sesiunea RSVP)
let GUEST_NAME_LS_KEY = `fioriuniti_guestname_${ALBUM.slug_public || ''}`;

// ---------- Utilitare ----------
function getCookie(name){
  const cookies = document.cookie ? document.cookie.split(';') : [];
  for(const c of cookies){
    const [k,v] = c.trim().split('=');
    if((k||'').trim() === name) return v ? decodeURIComponent(v) : '';
  }
  return null;
}
// Mesajele nu dispar singure (decizie 2026-11-16): rămân până le închide invitatul (×). Apar lângă formularul
// activ — dialogul deschis sau guestbook-ul (`langa`) —, altfel în caseta de jos. Erorile au role="alert".
// Al doilea parametru (durata) a rămas doar pentru apelurile existente; nu mai are efect.
const RE_SUCCES = /(✨|💌|🙏|copiat|salvat|trimis|încărcate|Adăugat|Eliminat)/i;
function zonaMesaj(langa){
  if(langa) return document.getElementById(langa);
  for(const id of ['deleteRequestModal','uploadSheet','uploadModal']){
    const d = document.getElementById(id);
    if(d && d.getAttribute('aria-hidden') === 'false') return d.querySelector('.modal-card') || d;
  }
  return null;
}
function umpleMesaj(box, msg){
  box.setAttribute('role', RE_SUCCES.test(msg) ? 'status' : 'alert');
  box.classList.toggle('gp-mesaj--eroare', !RE_SUCCES.test(msg));
  box.textContent = '';
  const text = document.createElement('span');
  text.className = 'gp-mesaj__text';
  text.textContent = msg;
  const x = document.createElement('button');
  x.type = 'button';
  x.className = 'gp-mesaj__inchide';
  x.setAttribute('aria-label', 'Închide mesajul');
  x.textContent = '×';
  x.addEventListener('click', ()=>{ box.classList.remove('show'); if(box.id !== 'toast') box.remove(); });
  box.append(text, x);
  box.classList.add('show');
}
function showToast(msg, _durata, langa){
  const zona = zonaMesaj(langa);
  if(zona){
    let box = zona.querySelector(':scope > .gp-mesaj');
    if(!box){ box = document.createElement('div'); box.className = 'gp-mesaj'; zona.appendChild(box); }
    umpleMesaj(box, msg);
    return;
  }
  const el = document.getElementById('toast');
  if(el) umpleMesaj(el, msg);
}
function human(size){
  if(size > 1024*1024) return (size/1024/1024).toFixed(1)+' MB';
  if(size > 1024) return (size/1024).toFixed(0)+' KB';
  return size+' B';
}
function apiFetch(url, opts={}){
  return fetch(url, {
    ...opts,
    headers: {
      'X-CSRFToken': getCookie('csrftoken') || '',
      'X-Requested-With': 'XMLHttpRequest',
      ...(opts.headers || {}),
    },
  });
}
function getToken(){
  const m = location.search.match(/(?:\?|&)token=([^&]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

// ---------- Hero ----------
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
  if(locationEl && ALBUM.location) locationEl.textContent = ALBUM.location;
  if(visEl && ALBUM.visibility){
    visEl.textContent = ALBUM.visibility === 'public' ? 'Public' : 'Privat — acces prin link';
  }
})();

// ---------- Mesaj oaspeți ----------
const guestNotice  = document.getElementById('guestNotice');
const guestMsgText = document.getElementById('guestMsgText');
const guestMsgToggle = document.getElementById('guestMsgToggle');
const MSG_STORAGE_KEY = `fioriuniti_msg_hidden_${ALBUM.slug_public||''}`;
const MSG_VALUE_KEY   = `fioriuniti_album_message_${ALBUM.slug_public||''}`;

function initGuestMessage(){
  if(!guestNotice || !guestMsgText) return;
  let message = ALBUM.guest_message || '';
  try{ const s = localStorage.getItem(MSG_VALUE_KEY); if(s) message = s; }catch(_e){}
  if(!message) return;
  guestMsgText.textContent = message;
  guestNotice.hidden = false;
  if(ALBUM.guest_message_variant === 'important') guestNotice.classList.add('notice--important');
  let hidden = false;
  try{ hidden = localStorage.getItem(MSG_STORAGE_KEY) === '1'; }catch(_e){}
  if(hidden){
    guestMsgText.style.display='none';
    guestMsgToggle.textContent='Arată mesajul';
    guestMsgToggle.setAttribute('aria-expanded','false');
  }
  guestMsgToggle?.addEventListener('click', ()=>{
    const isHidden = guestMsgText.style.display === 'none';
    guestMsgText.style.display = isHidden ? '' : 'none';
    guestMsgToggle.textContent = isHidden ? 'Ascunde mesajul' : 'Arată mesajul';
    guestMsgToggle.setAttribute('aria-expanded', String(isHidden));
    try{ localStorage.setItem(MSG_STORAGE_KEY, isHidden ? '0' : '1'); }catch(_e){}
  });
}
initGuestMessage();

const editor    = document.getElementById('guestMsgEditor');
const input     = document.getElementById('guestMsgInput');
const btnEdit   = document.getElementById('guestMsgEdit');
const btnCancel = document.getElementById('guestMsgCancel');
const btnSave   = document.getElementById('guestMsgSave');
function openEditor(){ if(editor){ input.value = ALBUM.guest_message || ''; editor.hidden=false; } }
function closeEditor(){ if(editor) editor.hidden=true; }
if(btnEdit){
  if(ALBUM.can_edit_message){ btnEdit.style.display='inline-flex'; btnEdit.addEventListener('click', openEditor); }
  else btnEdit.style.display='none';
}
btnCancel?.addEventListener('click', closeEditor);
btnSave?.addEventListener('click', async ()=>{
  const text = input.value.trim();
  if(!text){ showToast('Mesajul este gol.'); return; }
  if(text.length > 280){ showToast('Maxim 280 caractere.'); return; }
  if(!messageEndpoint) return;
  try{
    const resp = await apiFetch(messageEndpoint, {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({message: text}),
    });
    const data = await resp.json();
    if(!resp.ok) throw new Error(data.error || 'Eroare salvare.');
    ALBUM.guest_message = data.message || text;
    guestMsgText.textContent = ALBUM.guest_message;
    try{ localStorage.setItem(MSG_VALUE_KEY, ALBUM.guest_message); }catch(_e){}
    showToast('Mesaj salvat.');
    closeEditor();
    if(guestNotice) guestNotice.hidden = false;
  }catch(err){ showToast(err.message || 'Nu s-a putut salva.'); }
});

// ---------- Tab-uri galerie / guestbook ----------
const tabFotos     = document.getElementById('tabFotos');
const tabGuestbook = document.getElementById('tabGuestbook');
const panelFotos     = document.getElementById('panelFotos');
const panelGuestbook = document.getElementById('panelGuestbook');

function switchTab(active){
  const isGb = active === 'guestbook';
  tabFotos.classList.toggle('active', !isGb);
  tabFotos.setAttribute('aria-selected', String(!isGb));
  tabGuestbook.classList.toggle('active', isGb);
  tabGuestbook.setAttribute('aria-selected', String(isGb));
  panelFotos.hidden = isGb;
  panelGuestbook.hidden = !isGb;
  if(isGb) loadGuestbook();
}
tabFotos?.addEventListener('click', ()=> switchTab('fotos'));
tabGuestbook?.addEventListener('click', ()=> switchTab('guestbook'));

// ---------- Guestbook ----------
const guestbookList    = document.getElementById('guestbookList');
const guestbookEmpty   = document.getElementById('guestbookEmpty');
const guestbookLoading = document.getElementById('guestbookLoading');
const gbNume  = document.getElementById('gbNume');
const gbMesaj = document.getElementById('gbMesaj');
const gbSend  = document.getElementById('gbSend');
const guestbookBadge = document.getElementById('guestbookBadge');
let gbLoaded = false;

function gbAvatarColor(name){
  const colors = ['#2d4033','#566342','#172a1e','#8a8b87','#5b5c5c'];
  let h = 0;
  for(let i=0; i<name.length; i++) h = (h * 31 + name.charCodeAt(i)) & 0xFFFFFF;
  return colors[Math.abs(h) % colors.length];
}

function renderGuestbookMessages(messages){
  if(!guestbookList) return;
  guestbookList.innerHTML = '';
  if(!messages.length){
    if(guestbookEmpty) guestbookEmpty.hidden = false;
    return;
  }
  if(guestbookEmpty) guestbookEmpty.hidden = true;
  messages.forEach(m => {
    const card = document.createElement('article');
    card.className = 'gb-card';
    const initials = (m.autor_nume || '?').slice(0,2).toUpperCase();
    const avatarColor = gbAvatarColor(m.autor_nume || '');
    const date = new Date(m.created_at).toLocaleDateString('ro-RO',{day:'2-digit',month:'short',year:'numeric'});

    const avatar = document.createElement('div');
    avatar.className = 'gb-avatar';
    avatar.style.background = avatarColor;
    avatar.textContent = initials;

    const body = document.createElement('div');
    body.className = 'gb-body';
    const meta = document.createElement('div');
    meta.className = 'gb-meta';
    const strong = document.createElement('strong');
    strong.textContent = m.autor_nume || '';
    const dateSpan = document.createElement('span');
    dateSpan.className = 'gb-date';
    dateSpan.textContent = date;
    meta.append(strong, dateSpan);
    const text = document.createElement('p');
    text.className = 'gb-text';
    text.textContent = m.mesaj || '';
    body.append(meta, text);

    card.append(avatar, body);
    guestbookList.appendChild(card);
  });
}

function escHtml(s){
  const d = document.createElement('div');
  d.textContent = s || '';
  return d.innerHTML;
}

async function loadGuestbook(){
  if(gbLoaded || !guestbookEndpoint) return;
  gbLoaded = true;
  if(guestbookLoading) guestbookLoading.hidden = false;
  try{
    const resp = await apiFetch(guestbookEndpoint);
    const data = await resp.json();
    if(guestbookLoading) guestbookLoading.hidden = true;
    renderGuestbookMessages(data.mesaje || []);
    if(data.pending_count > 0 && IS_PREVIEW){
      if(guestbookBadge){ guestbookBadge.textContent = data.pending_count; guestbookBadge.hidden = false; }
    }
  }catch(_e){
    if(guestbookLoading) guestbookLoading.textContent = 'Nu s-a putut încărca guestbook-ul.';
  }
}

// Enable send button only when both fields filled
function updateGbSend(){
  if(gbSend) gbSend.disabled = !(gbNume?.value.trim() && gbMesaj?.value.trim());
}
gbNume?.addEventListener('input', updateGbSend);
gbMesaj?.addEventListener('input', updateGbSend);

gbSend?.addEventListener('click', async ()=>{
  const name = gbNume?.value.trim();
  const text = gbMesaj?.value.trim();
  if(!name || !text){ showToast('Completează numele și mesajul.', 0, 'gbForm'); return; }
  if(!guestbookEndpoint){ showToast('Funcție indisponibilă.', 0, 'gbForm'); return; }
  gbSend.disabled = true;
  try{
    const resp = await apiFetch(guestbookEndpoint, {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({autor_nume: name, mesaj: text}),
    });
    const data = await resp.json();
    if(!resp.ok) throw new Error(data.error || 'Eroare trimitere.');
    showToast('Mesaj trimis! Va apărea după aprobare. ✨', 0, 'gbForm');
    if(gbMesaj) gbMesaj.value = '';
    updateGbSend();
  }catch(err){ showToast(err.message || 'Nu s-a putut trimite.', 0, 'gbForm'); gbSend.disabled = false; }
});

// ---------- Grid foto ----------
const grid     = document.getElementById('grid');
const stateEl  = document.getElementById('state');
const sentinel = document.getElementById('sentinel');
const backTop  = document.getElementById('backTop');

const ACCESS_STATES = { ALLOWED:'ALLOWED', MISSING_TOKEN:'MISSING_TOKEN', NEEDS_NAME:'NEEDS_NAME', INVALID:'INVALID', RSVP_NO:'RSVP_NO', NOT_PRESENT:'NOT_PRESENT' };
const PAGE_SIZE = 16;
const MAX_FILES = 10;
const MAX_SIZE  = 25 * 1024 * 1024;
const MAX_VIDEO = uploadDirectEndpoint ? 500 * 1024 * 1024 : MAX_SIZE;  // video până la 500 MB doar direct în R2
const ALLOWED_TYPES = ['image/jpeg','image/png','image/webp','image/heic','image/heif','video/mp4','video/quicktime'];
let loading = false;
let page = 0;
let hasMore = true;
let currentItems = [];
const USING_API = mediaEndpoint.length > 0;

function getFavorites(){ try{ return JSON.parse(localStorage.getItem('fioriuniti_favs')||'[]'); }catch(_e){ return []; } }
function setFavorites(ids){ try{ localStorage.setItem('fioriuniti_favs', JSON.stringify(ids)); }catch(_e){} }
function toggleFav(id){ const favs = new Set(getFavorites()); favs.has(id)?favs.delete(id):favs.add(id); setFavorites([...favs]); return favs.has(id); }
function isFav(id){ return new Set(getFavorites()).has(id); }

let imgObserver;
function mountLazyObserver(){
  imgObserver?.disconnect();
  imgObserver = new IntersectionObserver((entries)=>{
    entries.forEach(e=>{
      if(e.isIntersecting){
        const img = e.target;
        img.src = img.dataset.src;
        img.addEventListener('load', ()=> img.classList.add('is-ready'), {once:true});
        imgObserver.unobserve(img);
      }
    });
  },{rootMargin:'200px'});
}

function createCard(mediaItem, idx){
  const card = document.createElement('figure');
  card.className = 'card';
  card.dataset.id  = mediaItem.id;
  card.dataset.idx = idx;

  if(mediaItem.status === 'pending'){
    card.classList.add('card--pending');
  }

  const img = document.createElement('img');
  img.loading = 'lazy';
  img.alt = mediaItem.caption || ' ';
  img.dataset.src = mediaItem.url_web;
  card.appendChild(img);

  const overlay = document.createElement('div');
  overlay.className = 'overlay';
  const pillL = document.createElement('div');
  pillL.className = 'pill';
  pillL.textContent = mediaItem.caption || ' ';
  const pillR = document.createElement('div');
  pillR.className = 'pill';
  pillR.textContent = `${mediaItem.likes_count || 0} ♥`;
  overlay.append(pillL, pillR);

  const actions = document.createElement('div');
  actions.className = 'actions';

  const likeBtn = document.createElement('button');
  likeBtn.className = 'icon-btn';
  likeBtn.setAttribute('aria-pressed', String(isFav(mediaItem.id)));
  likeBtn.title = 'Like';
  likeBtn.textContent = '♥';
  likeBtn.addEventListener('click', (e)=>{
    e.stopPropagation();
    const active = toggleFav(mediaItem.id);
    likeBtn.setAttribute('aria-pressed', String(active));
    showToast(active ? 'Adăugat la favorite' : 'Eliminat din favorite');
  });

  const dl = document.createElement('a');
  dl.className = 'icon-btn';
  dl.href = mediaItem.url_web;
  dl.setAttribute('download','');
  dl.title = 'Descarcă';
  dl.textContent = '↓';
  dl.addEventListener('click', e => e.stopPropagation());

  const deleteBtn = document.createElement('button');
  deleteBtn.className = 'icon-btn icon-btn--delete';
  deleteBtn.title = 'Cere ștergere';
  deleteBtn.textContent = '⚑';
  deleteBtn.addEventListener('click', (e)=>{
    e.stopPropagation();
    openDeleteRequest(mediaItem.id);
  });

  actions.append(likeBtn, dl, deleteBtn);
  card.append(overlay, actions);
  card.addEventListener('click', ()=> openLightbox(idx, currentItems));
  return card;
}

function renderSkeletons(n=6){
  if(!grid) return;
  const frag = document.createDocumentFragment();
  for(let i=0;i<n;i++){
    const sk = document.createElement('div');
    sk.className = 'skeleton';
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
  items.forEach((m, i)=> frag.appendChild(createCard(m, startIdx + i)));
  grid.appendChild(frag);
  mountLazyObserver();
  grid.querySelectorAll('img[data-src]').forEach(img=> imgObserver.observe(img));
}

async function loadNextPage(){
  if(loading) return;
  if(!grid) return;
  if(USING_API){
    // B90: și la prima pagină — o galerie goală sau o eroare lăsau page = 0, iar observatorul cerea page=1 în buclă
    if(!hasMore && !(page === 0 && PREFETCHED_MEDIA.length)) return;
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
      const resp = await apiFetch(`${mediaEndpoint}${connector}page=${nextPage}`);
      const data = await resp.json().catch(()=> null);
      clearSkeletons();
      if(!resp.ok || !data) throw new Error((data && data.error) || 'Nu s-a putut încărca galeria.');
      const items = Array.isArray(data.items) ? data.items : [];
      if(items.length){
        appendItems(items);
        page = nextPage;
        hasMore = Boolean(data.has_next);
      } else {
        hasMore = false;
        if(page === 0 && stateEl){ stateEl.hidden=false; stateEl.textContent='Nu sunt încă fotografii publice. Revino după eveniment.'; }
      }
    }catch(err){
      clearSkeletons();
      hasMore = false;  // B90: fără reîncercări în buclă; reîncărcarea paginii reia
      if(stateEl){ stateEl.hidden=false; stateEl.textContent=(err && err.message)||'Nu s-a putut încărca galeria.'; }
    }finally{ loading = false; }
    return;
  }
  if(page > 0 && !hasMore) return;
  loading = true;
  const start = page * PAGE_SIZE;
  const end   = start + PAGE_SIZE;
  const batch = PREFETCHED_MEDIA.slice(start, end);
  if(batch.length){
    appendItems(batch);
    page++;
    hasMore = end < PREFETCHED_MEDIA.length;
  } else if(page === 0 && stateEl){
    stateEl.hidden = false;
    stateEl.textContent = 'Nu sunt încă fotografii publice. Revino după eveniment.';
  }
  loading = false;
}

// ---------- Infinite scroll ----------
const sentinelObserver = new IntersectionObserver((entries)=>{
  entries.forEach(e=>{ if(e.isIntersecting) loadNextPage(); });
});
if(sentinel) sentinelObserver.observe(sentinel);

let _scrollTick = false;
window.addEventListener('scroll', ()=>{ if(_scrollTick) return; _scrollTick = true; requestAnimationFrame(()=>{ if(backTop) backTop.style.display = window.scrollY > 600 ? 'inline-flex':'none'; _scrollTick = false; }); }, {passive:true});
backTop?.addEventListener('click', ()=> window.scrollTo({top:0, behavior:'smooth'}));

grid?.addEventListener('contextmenu', (e)=>{
  if(e.target.tagName === 'IMG'){ e.preventDefault(); showToast('Folosiți butonul ↓ sau descărcați din lightbox.'); }
});

// ---------- Copy link ----------
document.getElementById('copyLinkBtn')?.addEventListener('click', async ()=>{
  try{ await navigator.clipboard.writeText(PUBLIC_ALBUM_LINK); showToast('Link copiat!'); }
  catch(_e){ showToast('Nu s-a putut copia.'); }
});

const downloadZipBtn = document.getElementById('downloadZipBtn');
downloadZipBtn?.addEventListener('click', ()=>{
  if(!HAS_TOKEN){ showToast('Token lipsă.'); return; }
  // Fără token în URL, serverul îl ia din browser (cookie-ul de la QR / sesiunea RSVP)
  const base = guestUploadEndpoint.replace('upload-guest','download-zip');
  window.location.href = GUEST_TOKEN ? `${base}?token=${encodeURIComponent(GUEST_TOKEN)}` : base;
});

// ---------- Lightbox ----------
const lb          = document.getElementById('lightbox');
const lbImg       = document.getElementById('lbImg');
const lbCounter   = document.getElementById('lbCounter');
const lbInfo      = document.getElementById('lbInfo');
const lbLike      = document.getElementById('lbLike');
const lbDownload  = document.getElementById('lbDownload');
const lbPrev      = document.getElementById('lbPrev');
const lbNext      = document.getElementById('lbNext');
const lbClose     = document.getElementById('lbClose');
const lbPlay      = document.getElementById('lbPlay');
const lbDeleteRequest = document.getElementById('lbDeleteRequest');
let lbItems = [];
let lbIndex = 0;
let slideInterval = null;

function openLightbox(startIdx, items){
  if(!lb) return;
  lbItems = items;
  lbIndex = startIdx;
  lb.classList.add('open');
  lb.setAttribute('aria-hidden','false');
  updateLightbox();
  lbClose?.focus();
}
function closeLightbox(){
  if(!lb) return;
  lb.classList.remove('open');
  lb.setAttribute('aria-hidden','true');
  stopSlide();
}
function updateLightbox(){
  if(!lbItems.length) return;
  const m = lbItems[lbIndex];
  if(!m) return;
  lbImg.src = m.url_retina || m.url_web;
  lbImg.alt = m.caption || 'Fotografie';
  lbCounter.textContent = `${lbIndex+1} / ${lbItems.length}`;
  lbInfo.textContent = (m.caption||'') + (m.uploader_name ? ` — ${m.uploader_name}` : '');
  if(lbDownload) lbDownload.href = m.url_web;
  if(lbDeleteRequest) lbDeleteRequest.dataset.mediaId = m.id;
  if(lbLike) lbLike.onclick = ()=>{ const a=toggleFav(m.id); showToast(a?'Adăugat la favorite':'Eliminat din favorite'); };
}
function next(){ lbIndex=(lbIndex+1)%lbItems.length; updateLightbox(); }
function prev(){ lbIndex=(lbIndex-1+lbItems.length)%lbItems.length; updateLightbox(); }
function startSlide(){ stopSlide(); if(lbPlay) lbPlay.textContent='Stop'; slideInterval=setInterval(next,2500); }
function stopSlide(){ if(slideInterval){ clearInterval(slideInterval); slideInterval=null; if(lbPlay) lbPlay.textContent='► Slide'; } }

lbNext?.addEventListener('click', next);
lbPrev?.addEventListener('click', prev);
lbClose?.addEventListener('click', closeLightbox);
lbPlay?.addEventListener('click', ()=> slideInterval?stopSlide():startSlide());
lb?.addEventListener('click', (e)=>{ if(e.target===lb) closeLightbox(); });
lbDeleteRequest?.addEventListener('click', ()=>{ const id=lbDeleteRequest.dataset.mediaId; if(id){ closeLightbox(); openDeleteRequest(id); } });
window.addEventListener('keydown', (e)=>{
  if(lb && lb.classList.contains('open')){
    if(e.key==='Escape') closeLightbox();
    if(e.key==='ArrowRight') next();
    if(e.key==='ArrowLeft') prev();
  }
});

// ---------- Upload owner (modal) ----------
const uploadModal  = document.getElementById('uploadModal');
const uploadClose  = document.getElementById('uploadClose');
const uploadCancel = document.getElementById('uploadCancel');
const uploadSend   = document.getElementById('uploadSend');
const drop         = document.getElementById('drop');
const fileInput    = document.getElementById('fileInput');
const fileList     = document.getElementById('fileList');
const gdpr         = document.getElementById('gdpr');

let queue = [];

function openUpload(){ uploadModal?.classList.add('open'); uploadModal?.setAttribute('aria-hidden','false'); }
function closeUpload(){ uploadModal?.classList.remove('open'); uploadModal?.setAttribute('aria-hidden','true'); }

function addFilesToQueue(files, listEl, queueRef){
  for(const f of files){
    if(queueRef.length >= MAX_FILES){ showToast('Maxim 10 fișiere simultan.'); break; }
    if(!ALLOWED_TYPES.includes(f.type)){ showToast('Format neacceptat: '+f.type); continue; }
    const limita = f.type.startsWith('video/') ? MAX_VIDEO : MAX_SIZE;
    if(f.size > limita){ showToast(`Fișier prea mare (${human(f.size)}). Max ${human(limita)}.`); continue; }
    const id = Math.random().toString(36).slice(2,9);
    queueRef.push({id, file:f});
  }
  renderQueueInto(queueRef, listEl);
}

function renderQueueInto(queueRef, listEl){
  if(!listEl) return;
  listEl.innerHTML='';
  queueRef.forEach(item=>{
    const row = document.createElement('div');
    row.className='file';
    const thumb = document.createElement('div');
    thumb.style.cssText='width:48px;height:48px;border-radius:8px;background:#eee;flex-shrink:0;overflow:hidden';
    if(item.file.type.startsWith('image/')){
      const img = document.createElement('img');
      img.style.cssText='width:48px;height:48px;object-fit:cover;';
      img.src = URL.createObjectURL(item.file);
      thumb.appendChild(img);
    }
    const info = document.createElement('div');
    info.style.cssText='flex:1;min-width:0';
    const nameDiv = document.createElement('div');
    nameDiv.style.cssText='overflow:hidden;text-overflow:ellipsis;white-space:nowrap';
    nameDiv.textContent = item.file.name;
    const sizeDiv = document.createElement('div');
    sizeDiv.className = 'muted';
    sizeDiv.textContent = human(item.file.size);
    info.append(nameDiv, sizeDiv);
    const rm = document.createElement('button');
    rm.className='x'; rm.textContent='×';
    rm.onclick=()=>{ const idx=queueRef.findIndex(q=>q.id===item.id); if(idx!==-1) queueRef.splice(idx,1); renderQueueInto(queueRef,listEl); };
    row.append(thumb, info, rm);
    listEl.appendChild(row);
  });
}

function doUploadWithProgress(endpoint, queueRef, gdprEl, extraFields={}, progressListEl){
  return new Promise((resolve)=>{
    if(!endpoint){ showToast('Încărcarea nu este disponibilă.'); resolve(false); return; }
    if(gdprEl && !gdprEl.checked){ showToast('Bifați acordul.'); resolve(false); return; }
    if(!queueRef.length){ showToast('Nu ai selectat fișiere.'); resolve(false); return; }

    // S8: direct în R2 (fișierul nu trece prin server); local, fără R2, rămâne upload-ul prin server
    const progressBar = progressListEl ? progressListEl.querySelector('.upload-global-progress') : null;
    if(uploadDirectEndpoint && window.FioriUploadDirect){
      const campuri = {...extraFields, ...(GUEST_TOKEN ? {token: GUEST_TOKEN} : {})};
      window.FioriUploadDirect.incarca(uploadDirectEndpoint, queueRef.map(q=> q.file), campuri, pct=>{
        if(!progressBar) return;
        progressBar.style.width = pct + '%';
        progressBar.textContent = pct < 100 ? pct + '%' : '✓';
      }).then(rez=>{
        if(!rez.items.length){ showToast(rez.error || 'Încărcarea a eșuat.'); resolve(false); return; }
        if(rez.errors.length) showToast(rez.errors[0]);
        resolve(rez.items);
      }).catch(()=>{ showToast('Eroare rețea. Încearcă din nou.'); resolve(false); });
      return;
    }

    const form = new FormData();
    queueRef.forEach(item=> form.append('files', item.file, item.file.name));
    for(const [k,v] of Object.entries(extraFields)) form.append(k, v);
    if(GUEST_TOKEN) form.append('token', GUEST_TOKEN);

    // Bara de progres globală (un singur XHR pentru toate fișierele)

    const xhr = new XMLHttpRequest();
    xhr.open('POST', endpoint);
    xhr.setRequestHeader('X-CSRFToken', getCookie('csrftoken') || '');
    xhr.setRequestHeader('X-Requested-With', 'XMLHttpRequest');

    xhr.upload.addEventListener('progress', (e)=>{
      if(!e.lengthComputable || !progressBar) return;
      const pct = Math.round((e.loaded / e.total) * 100);
      progressBar.style.width = pct + '%';
      progressBar.textContent = pct < 100 ? pct + '%' : '✓';
    });

    xhr.addEventListener('load', ()=>{
      let data = {};
      try{ data = JSON.parse(xhr.responseText); }catch(_e){}
      if(xhr.status < 200 || xhr.status >= 300){
        showToast((data && data.error) || 'Încărcarea a eșuat.');
        resolve(false); return;
      }
      if(data.errors?.length) showToast(data.errors[0]);
      resolve(data.items?.length ? data.items : false);
    });

    xhr.addEventListener('error', ()=>{ showToast('Eroare rețea. Încearcă din nou.'); resolve(false); });
    xhr.send(form);
  });
}

// Alias pentru compatibilitate internă
async function doUpload(endpoint, queueRef, gdprEl, extraFields={}, progressListEl){
  return doUploadWithProgress(endpoint, queueRef, gdprEl, extraFields, progressListEl);
}

async function refreshGrid(){
  grid && (grid.innerHTML='');
  currentItems=[]; page=0; hasMore=true; PREFETCHED_MEDIA=[];
  await loadNextPage();
}

function wireDropZone(dropEl, inputEl, queueRef, listEl){
  if(!dropEl || !inputEl) return;
  ['dragenter','dragover'].forEach(ev=> dropEl.addEventListener(ev, e=>{ e.preventDefault(); dropEl.classList.add('drag'); }));
  ['dragleave','drop'].forEach(ev=> dropEl.addEventListener(ev, e=>{ e.preventDefault(); dropEl.classList.remove('drag'); }));
  dropEl.addEventListener('drop', e=> addFilesToQueue(e.dataTransfer.files||[], listEl, queueRef));
  inputEl.addEventListener('change', e=> addFilesToQueue(e.target.files||[], listEl, queueRef));
}
wireDropZone(drop, fileInput, queue, fileList);

uploadClose?.addEventListener('click', closeUpload);
uploadCancel?.addEventListener('click', closeUpload);
uploadSend?.addEventListener('click', async ()=>{
  uploadSend.disabled=true;
  const progressWrap = document.getElementById('ownerProgressWrap');
  if(progressWrap){ progressWrap.hidden=false; const bar=progressWrap.querySelector('.bar'); if(bar){ bar.style.width='0'; bar.textContent=''; } }
  const items = await doUpload(uploadEndpoint, queue, gdpr, {}, progressWrap);
  if(items){ queue=[]; renderQueueInto(queue,fileList); closeUpload(); showToast('Fișiere încărcate! ✨'); await refreshGrid(); }
  if(progressWrap) progressWrap.hidden=true;
  uploadSend.disabled=false;
});

// ---------- Bottom sheet (guest upload) ----------
const sheetBackdrop  = document.getElementById('sheetBackdrop');
const uploadSheet    = document.getElementById('uploadSheet');
const sheetClose     = document.getElementById('sheetClose');
const stickyUploadBtn= document.getElementById('stickyUploadBtn');
const sheetTabs      = uploadSheet?.querySelectorAll('.sheet-tab');
const sheetTabFoto   = document.getElementById('sheetTabFoto');
const sheetTabMesaj  = document.getElementById('sheetTabMesaj');
const sheetNume        = document.getElementById('sheetNume');
const sheetFileInput   = document.getElementById('sheetFileInput');
const sheetFileList    = document.getElementById('sheetFileList');
const sheetDrop        = document.getElementById('sheetDrop');
const sheetGdpr        = document.getElementById('sheetGdpr');
const sheetSend        = document.getElementById('sheetSend');
const sheetMesajNume   = document.getElementById('sheetMesajNume');
const sheetMesajText   = document.getElementById('sheetMesajText');
const sheetMesajSend   = document.getElementById('sheetMesajSend');
let sheetQueue = [];

function openSheet(){
  if(!uploadSheet) return;
  // Pre-fill name from localStorage
  const saved = localStorage.getItem(GUEST_NAME_LS_KEY) || '';
  if(sheetNume && saved) sheetNume.value = saved;
  if(sheetMesajNume && saved) sheetMesajNume.value = saved;
  sheetBackdrop && (sheetBackdrop.hidden = false);
  uploadSheet.classList.add('open');
  uploadSheet.setAttribute('aria-hidden','false');
  sheetNume?.focus();
}
function closeSheet(){
  if(!uploadSheet) return;
  sheetBackdrop && (sheetBackdrop.hidden = true);
  uploadSheet.classList.remove('open');
  uploadSheet.setAttribute('aria-hidden','true');
}
function switchSheetTab(tab){
  sheetTabs?.forEach(t=>{
    const active = t.dataset.tab === tab;
    t.classList.toggle('active', active);
    t.setAttribute('aria-selected', String(active));
  });
  if(sheetTabFoto)  sheetTabFoto.hidden  = (tab !== 'foto');
  if(sheetTabMesaj) sheetTabMesaj.hidden = (tab !== 'mesaj');
}

stickyUploadBtn?.addEventListener('click', openSheet);
sheetClose?.addEventListener('click', closeSheet);
sheetBackdrop?.addEventListener('click', closeSheet);
sheetTabs?.forEach(t=> t.addEventListener('click', ()=> switchSheetTab(t.dataset.tab)));

wireDropZone(sheetDrop, sheetFileInput, sheetQueue, sheetFileList);

sheetSend?.addEventListener('click', async ()=>{
  const name = sheetNume?.value.trim();
  if(!name){ showToast('Introdu numele tău.'); return; }
  sheetSend.disabled=true;
  const progressWrap = document.getElementById('sheetProgressWrap');
  if(progressWrap){ progressWrap.hidden=false; const bar=progressWrap.querySelector('.bar'); if(bar){ bar.style.width='0'; bar.textContent=''; } }
  // Turnstile: tokenul de unică folosință din widget-ul din sheet; widget-ul se resetează după trimitere.
  const turnstileToken = document.querySelector('#sheetTurnstile [name="cf-turnstile-response"]')?.value || '';
  const items = await doUpload(guestUploadEndpoint, sheetQueue, sheetGdpr,
                               {uploader_name: name, 'cf-turnstile-response': turnstileToken}, progressWrap);
  window.turnstile?.reset(document.querySelector('#sheetTurnstile .cf-turnstile'));
  if(progressWrap) progressWrap.hidden=true;
  if(items){
    sheetQueue=[]; renderQueueInto(sheetQueue, sheetFileList);
    localStorage.setItem(GUEST_NAME_LS_KEY, name);
    const autoApprove = ALBUM.gallery_auto_approve;
    closeSheet();
    showToast(autoApprove ? 'Amintire trimisă și publicată! ✨' : 'Amintire trimisă! Organizatorul o va aproba în curând. ✨', 3000);
    if(autoApprove) await refreshGrid();
  }
  sheetSend.disabled=false;
});

sheetMesajSend?.addEventListener('click', async ()=>{
  const name = sheetMesajNume?.value.trim();
  const text = sheetMesajText?.value.trim();
  if(!name || !text){ showToast('Completează numele și mesajul.'); return; }
  if(!guestbookEndpoint){ showToast('Funcție indisponibilă.'); return; }
  sheetMesajSend.disabled=true;
  try{
    const resp = await apiFetch(guestbookEndpoint, {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({autor_nume: name, mesaj: text}),
    });
    const data = await resp.json();
    if(!resp.ok) throw new Error(data.error || 'Eroare.');
    localStorage.setItem(GUEST_NAME_LS_KEY, name);
    if(sheetMesajText) sheetMesajText.value='';
    closeSheet();
    showToast('Mesaj trimis! Va apărea după aprobare. 💌', 3000);
  }catch(err){ showToast(err.message||'Nu s-a putut trimite.'); }
  sheetMesajSend.disabled=false;
});

// ---------- Cerere ștergere ----------
const deleteModal       = document.getElementById('deleteRequestModal');
const deleteRequestClose  = document.getElementById('deleteRequestClose');
const deleteRequestCancel = document.getElementById('deleteRequestCancel');
const deleteRequestSend   = document.getElementById('deleteRequestSend');
const deleteRequestNume   = document.getElementById('deleteRequestNume');
const deleteRequestText   = document.getElementById('deleteRequestText');
const deleteRequestMediaId= document.getElementById('deleteRequestMediaId');

function openDeleteRequest(mediaId){
  if(!deleteModal) return;
  if(deleteRequestMediaId) deleteRequestMediaId.value = mediaId;
  const saved = localStorage.getItem(GUEST_NAME_LS_KEY) || '';
  if(deleteRequestNume && saved) deleteRequestNume.value = saved;
  if(deleteRequestText) deleteRequestText.value='';
  deleteModal.classList.add('open');
  deleteModal.setAttribute('aria-hidden','false');
  deleteRequestNume?.focus();
}
function closeDeleteRequest(){
  deleteModal?.classList.remove('open');
  deleteModal?.setAttribute('aria-hidden','true');
}

deleteRequestClose?.addEventListener('click', closeDeleteRequest);
deleteRequestCancel?.addEventListener('click', closeDeleteRequest);
deleteModal?.addEventListener('click', (e)=>{ if(e.target===deleteModal) closeDeleteRequest(); });

deleteRequestSend?.addEventListener('click', async ()=>{
  const mediaId  = deleteRequestMediaId?.value;
  const name     = deleteRequestNume?.value.trim();
  const motivEl  = deleteModal?.querySelector('input[name="motiv"]:checked');
  const motivCod = motivEl ? motivEl.value : 'altul';
  const motivText= deleteRequestText?.value.trim();
  if(!name){ showToast('Introdu numele tău.'); return; }
  if(!mediaId || !cerereStergereEndpoint){ showToast('Eroare configurare.'); return; }
  deleteRequestSend.disabled=true;
  try{
    const resp = await apiFetch(cerereStergereEndpoint, {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({media_id: mediaId, nume: name, motiv_cod: motivCod, motiv_text: motivText}),
    });
    const data = await resp.json();
    if(!resp.ok) throw new Error(data.error||'Eroare trimitere cerere.');
    localStorage.setItem(GUEST_NAME_LS_KEY, name);
    closeDeleteRequest();
    showToast('Cerere de ștergere trimisă. Organizatorul va decide. 🙏', 3000);
  }catch(err){ showToast(err.message||'Nu s-a putut trimite cererea.'); }
  deleteRequestSend.disabled=false;
});

// ---------- Gate acces ----------
const gate     = document.getElementById('accessGate');
const gateMsg  = document.getElementById('gateMsg');
const gateRetry= document.getElementById('gateRetry');
const gateClose= document.getElementById('gateClose');

const gateJoin = document.getElementById('gateJoin');
const gateNume = document.getElementById('gateNume');

gateRetry?.addEventListener('click', ()=> init());
// B92: intrat cu codul QR → numele → token propriu (cookie), apoi galeria
gateJoin?.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const nume = gateNume?.value.trim();
  if(!nume){ gateNume?.focus(); return; }
  const btn = document.getElementById('gateJoinSend');
  if(btn) btn.disabled = true;
  try{
    const resp = await apiFetch(joinEndpoint, {
      method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({nume}),
    });
    const data = await resp.json().catch(()=> null);
    if(!resp.ok){ gateMsg.textContent = (data && data.error) || 'Nu am putut deschide galeria. Reîncearcă.'; return; }
    await init();  // reverifică accesul (acum cu token) și încarcă galeria
  }finally{ if(btn) btn.disabled = false; }
});
gateClose?.addEventListener('click', ()=>{ gate?.classList.remove('open'); gate?.setAttribute('aria-hidden','true'); });

async function validateAccessOnServer(token){
  if(IS_PREVIEW) return {status: ACCESS_STATES.ALLOWED, can_upload: true};
  if(!accessEndpoint) return {status: ACCESS_STATES.ALLOWED};
  try{
    const resp = await apiFetch(accessEndpoint, {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({token: token || ''}),
    });
    const data = await resp.json().catch(()=> null);  // B89: o pagină HTML de eroare nu ajunge la invitat ca text brut
    if(!resp.ok || !data) throw new Error((data && data.error) || 'Nu am putut verifica accesul. Reîncercați peste câteva momente.');
    return data;
  }catch(err){
    return {status: ACCESS_STATES.INVALID, error: err.message, can_upload: false};
  }
}

// B98: fără scurtătura din sessionStorage — la reîncărcare sărea verificarea, iar butoanele de
// încărcare / ZIP nu mai apăreau. Verificarea e un singur POST mic.
async function ensureAccess(){
  if(IS_PREVIEW){ showUploadControls(); return true; }  // organizatorul: butonul de upload din bară
  if(!gate) return true;
  GUEST_TOKEN = getToken();
  const res = await validateAccessOnServer(GUEST_TOKEN);
  ACCESS_STATE = res.status;
  if(gateJoin) gateJoin.hidden = res.status !== ACCESS_STATES.NEEDS_NAME;
  if(res.status === ACCESS_STATES.ALLOWED){
    gate.classList.remove('open');
    gate.setAttribute('aria-hidden','true');
    CAN_UPLOAD = Boolean(res.can_upload);
    HAS_TOKEN = Boolean(res.has_token || GUEST_TOKEN);
    if(res.guest_name){ try{ localStorage.setItem(GUEST_NAME_LS_KEY, res.guest_name); }catch(_e){} }
    showUploadControls();
    return true;
  }
  CAN_UPLOAD = false;
  hideUploadControls();
  if(res.error) gateMsg.textContent = res.error;
  else {
    switch(res.status){
      case ACCESS_STATES.NEEDS_NAME: gateMsg.textContent='Bine ai venit! Scrie-ți numele, ca mirii să știe de la cine sunt pozele.'; break;
      case ACCESS_STATES.MISSING_TOKEN: gateMsg.textContent='Lipsește accesul. Scanează codul QR de la eveniment sau deschide galeria din linkul primit la confirmare.'; break;
      case ACCESS_STATES.RSVP_NO: gateMsg.textContent='Accesul este disponibil doar invitaților care au răspuns „DA".'; break;
      case ACCESS_STATES.NOT_PRESENT: gateMsg.textContent='Accesul se activează după check-in la eveniment.'; break;
      default: gateMsg.textContent='Token sau link invalid. Verifică invitația sau cere un link nou.'; break;
    }
  }
  gate.classList.add('open');
  gate.setAttribute('aria-hidden','false');
  return false;
}

function showUploadControls(){
  // Owner preview → buton toolbar clasic
  if(IS_PREVIEW && uploadEndpoint){
    const bar = document.getElementById('guestUploadBar');
    if(bar){ bar.hidden=false; bar.querySelector('#uploadBtn')?.addEventListener('click', openUpload); }
    return;
  }
  // Guest cu token → buton download ZIP propriile poze
  if(HAS_TOKEN && downloadZipBtn) downloadZipBtn.hidden = false;
  // Guest cu token + allow_upload → sticky bottom sheet
  if(CAN_UPLOAD && guestUploadEndpoint){
    if(stickyUploadBtn) stickyUploadBtn.hidden = false;
  }
}
function hideUploadControls(){
  if(stickyUploadBtn) stickyUploadBtn.hidden = true;
  const bar = document.getElementById('guestUploadBar');
  if(bar) bar.hidden = true;
}

// ---------- Init ----------
async function init(){
  if(stateEl){ stateEl.hidden=false; stateEl.textContent='Se încarcă fotografiile…'; }
  const ok = await ensureAccess();
  if(!ok){
    if(stateEl){ stateEl.hidden=false; stateEl.textContent='Acces restricționat. Scanează codul QR de la eveniment sau deschide linkul din invitație.'; }
    return;
  }
  if(typeof MEDIA === 'string'){ try{ MEDIA=JSON.parse(MEDIA); }catch(_e){ MEDIA=[]; } }
  PREFETCHED_MEDIA = Array.isArray(MEDIA) ? MEDIA.slice() : [];
  if(USING_API){ hasMore = initialPage>0 ? initialHasMore : true; }
  else { hasMore = PREFETCHED_MEDIA.length > PAGE_SIZE; }
  await loadNextPage();
}

init();
