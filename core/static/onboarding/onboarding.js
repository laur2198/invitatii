// Onboarding: arată doar câmpurile pentru varianta de dată aleasă. Fără JS, ambele rămân vizibile
// și serverul folosește varianta bifată.
(function () {
  var grup = document.getElementById('ob-data');
  if (!grup) return;
  var radiouri = grup.querySelectorAll('input[name="mod_data"]');
  var blocuri = grup.querySelectorAll('.ob-mod');

  function actualizeaza() {
    var ales = grup.querySelector('input[name="mod_data"]:checked');
    var mod = ales ? ales.value : 'exacta';
    blocuri.forEach(function (bloc) { bloc.hidden = bloc.dataset.mod !== mod; });
  }

  radiouri.forEach(function (r) { r.addEventListener('change', actualizeaza); });
  actualizeaza();
})();
