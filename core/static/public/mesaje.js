// Mesajele de pe paginile publice (RSVP): rămân vizibile până le închide invitatul; nu dispar singure.
// Închiderea unei copii (lângă formular sau sus) le închide pe amândouă.
(function () {
  document.addEventListener('click', function (e) {
    var buton = e.target.closest('[data-inchide-mesaj]');
    if (!buton) return;
    var id = buton.getAttribute('data-inchide-mesaj');
    document.querySelectorAll('.pub-mesaj[data-mesaj="' + id + '"]').forEach(function (m) { m.remove(); });
    document.querySelectorAll('.pub-mesaje').forEach(function (z) { if (!z.querySelector('.pub-mesaj')) z.remove(); });
  });
})();
