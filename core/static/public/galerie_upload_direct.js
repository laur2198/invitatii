/* =========================================================
   galerie_upload_direct.js — upload direct din browser în R2 (S8)
   1. POST inițiere (serverul verifică dreptul, tipul, mărimea, cota) → URL-uri semnate
   2. PUT direct în R2: un singur PUT (≤ 25 MB) sau pe părți de 10 MB (multipart, fiecare parte reîncercată)
   3. POST confirmare → serverul verifică mărimea reală, apoi validează conținutul în fundal
   Un fișier care nu ajunge e anulat imediat (eliberează cota). Fișierul nu trece prin serverul nostru.
   ========================================================= */
(function(){
  'use strict';
  const INCERCARI_PARTE = 3;

  function cookie(nume){
    const m = document.cookie.match(new RegExp('(?:^|; )' + nume + '=([^;]*)'));
    return m ? decodeURIComponent(m[1]) : '';
  }

  async function postJson(url, corp){
    const r = await fetch(url, {
      method: 'POST', credentials: 'same-origin',
      headers: {'Content-Type': 'application/json', 'X-CSRFToken': cookie('csrftoken'),
                'X-Requested-With': 'XMLHttpRequest'},
      body: JSON.stringify(corp),
    });
    let date = {};
    try{ date = await r.json(); }catch(_e){ date = {}; }
    return {ok: r.ok, date};
  }

  // PUT cu progres (fetch nu raportează progresul upload-ului); întoarce ETag-ul (pentru multipart).
  function put(url, corp, antete, laProgres){
    return new Promise((rezolva, respinge)=>{
      const xhr = new XMLHttpRequest();
      xhr.open('PUT', url);
      for(const [k, v] of Object.entries(antete || {})) xhr.setRequestHeader(k, v);
      xhr.upload.addEventListener('progress', e=>{ if(e.lengthComputable) laProgres(e.loaded); });
      xhr.addEventListener('load', ()=>{
        if(xhr.status >= 200 && xhr.status < 300){ laProgres(corp.size); rezolva(xhr.getResponseHeader('ETag')); }
        else respinge(new Error('PUT ' + xhr.status));
      });
      xhr.addEventListener('error', ()=> respinge(new Error('rețea')));
      xhr.send(corp);
    });
  }

  async function urcaPeParti(fisier, instr, laProgres){
    const parti = [];
    for(let i = 0; i < instr.urls.length; i++){
      const inceput = i * instr.parte;
      const bucata = fisier.slice(inceput, Math.min(inceput + instr.parte, fisier.size));
      for(let incercare = 1; ; incercare++){
        try{
          const etag = await put(instr.urls[i], bucata, {}, n=> laProgres(inceput + n));
          if(!etag) throw new Error('fără ETag (CORS: ExposeHeaders ETag)');
          parti.push({PartNumber: i + 1, ETag: etag});
          break;
        }catch(err){
          if(incercare >= INCERCARI_PARTE) throw err;
        }
      }
    }
    return parti;
  }

  /**
   * @param {string} endpoint  URL-ul de inițiere (…/upload-direct/)
   * @param {File[]} fisiere
   * @param {object} campuri   uploader_name, caption, token, cf-turnstile-response
   * @param {function} laProgres  procent 0–100, pe tot lotul
   * @returns {Promise<{items: object[], errors: string[], error?: string}>}
   */
  async function incarca(endpoint, fisiere, campuri, laProgres){
    const progres = laProgres || function(){};
    const init = await postJson(endpoint, {
      ...campuri, files: fisiere.map(f=> ({name: f.name, type: f.type, size: f.size})),
    });
    const erori = [...(init.date.errors || [])];
    if(!init.ok || !init.date.items) return {items: [], errors: erori, error: init.date.error || erori[0]};

    const total = init.date.items.reduce((s, it)=> s + fisiere[it.index].size, 0) || 1;
    let terminat = 0;
    const deConfirmat = [], esuate = [];
    for(const instr of init.date.items){
      const fisier = fisiere[instr.index];
      const laFisier = n=> progres(Math.min(99, Math.round((terminat + n) / total * 100)));
      try{
        if(instr.metoda === 'multipart'){
          deConfirmat.push({id: instr.id, parts: await urcaPeParti(fisier, instr, laFisier)});
        }else{
          await put(instr.url, fisier, instr.headers, laFisier);
          deConfirmat.push({id: instr.id});
        }
      }catch(_err){
        esuate.push(instr.id);
        erori.push(fisier.name + ': încărcarea a eșuat. Încearcă din nou.');
      }
      terminat += fisier.size;
    }
    if(esuate.length) postJson(endpoint + 'anuleaza/', {token: campuri.token, ids: esuate});
    if(!deConfirmat.length) return {items: [], errors: erori, error: erori[0]};

    const conf = await postJson(endpoint + 'confirma/', {token: campuri.token, items: deConfirmat});
    progres(100);
    erori.push(...(conf.date.errors || []));
    return {items: conf.date.items || [], errors: erori, error: conf.ok ? undefined : (conf.date.error || erori[0])};
  }

  window.FioriUploadDirect = {incarca};
})();
