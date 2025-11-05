//// CATALOG ////

// Modal logic
const modal = document.getElementById('modal');
const mTitle = document.getElementById('mTitle');
const mDesc = document.getElementById('mDesc');
const mImg  = document.getElementById('mImg');
const mPrice= document.getElementById('mPrice');
const mClose= document.getElementById('mClose');

document.addEventListener('click', (e)=>{
  const btn = e.target.closest('[data-open-modal]');
  if(btn){
    e.preventDefault();
    mTitle.textContent = btn.dataset.title;
    mDesc.textContent  = btn.dataset.description;
    mImg.src = btn.dataset.img;
    mPrice.textContent = btn.dataset.price + ' RON';
    modal.classList.add('open');
  }
  if(e.target === modal) modal.classList.remove('open');
});

if(mClose) mClose.addEventListener('click', ()=> modal.classList.remove('open'));

// Mobile nav drawer
(function(){
  const hamb = document.getElementById('hamb');
  const drawer = document.getElementById('navDrawer');
  if(!hamb || !drawer) return;

  const setState = (open) => {
    drawer.setAttribute('aria-hidden', open ? 'false' : 'true');
    drawer.classList.toggle('is-open', open);
    drawer.hidden = !open;
  };

  setState(false);

  hamb.addEventListener('click', () => {
    const isOpen = drawer.classList.contains('is-open');
    setState(!isOpen);
  });

  drawer.querySelectorAll('a').forEach((link) => {
    link.addEventListener('click', () => setState(false));
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') setState(false);
  });
})();
