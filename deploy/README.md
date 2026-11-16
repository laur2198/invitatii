# deploy/ — producție și staging

| Fișier | Ce e |
|---|---|
| `CE_FACE_LAURENTIU.md` | **Începe aici.** Conturile, cheile și înregistrările DNS de creat, în ordine |
| `VPS-SETUP.md` | Setup-ul serverului, pas cu pas (Ubuntu 24.04, Hetzner) |
| `deploy.sh` | Deploy: git → pip → check --deploy → migrate → collectstatic → restart → /healthz/ |
| `nginx/fioriuniti.conf` | nginx: Cloudflare real_ip, statice, limită upload 100 MB, prod + staging |
| `nginx/fioriuniti-proxy.conf` | Antetele către gunicorn (X-Real-IP, X-Forwarded-Proto) |
| `scripts/cloudflare-ip.sh` | Lista de IP-uri Cloudflare → nginx real_ip + ufw (443 doar Cloudflare) |
| `systemd/` | gunicorn, Celery worker și beat, backup + timer, lista Cloudflare + timer (șabloane `@prod` / `@staging`) |
| `backup/backup.sh` | pg_dump → age (cheia publică) → R2, retenție 14 zile |
| `backup/restaurare.sh` | Restaurare într-o bază nouă, cu cheia privată din password manager |
| `backup/r2_backup.py` | Încărcare / listare / curățare în bucket-ul R2 de backup |
| `securitate/` | SSH doar cu cheie (fără root) și fail2ban |

Ce a fost verificat local, în acest repo:
- `shellcheck` pe toate scripturile;
- `nginx -t` și o rulare reală cu nginx 1.24 (versiunea din Ubuntu 24.04), în fața gunicorn:
  - `/healthz/` răspunde prin nginx;
  - un host necunoscut e respins;
  - `www` face 301;
  - un `CF-Connecting-IP` venit de la un IP care nu e Cloudflare e ignorat;
  - un upload de peste 100 MB primește 413;
- `sshd -t`, `systemd-analyze verify`;
- backup-ul cap-coadă pe PostgreSQL 16, cu un bucket local în locul R2:
  - criptarea age a funcționat;
  - restaurarea într-o bază nouă a dat aceleași numărători;
  - o cheie greșită e refuzată;
  - retenția de 14 zile funcționează.

Neverificat (necesită serverul și conturile reale): R2, Cloudflare (origin cert, real_ip cu trafic real), ufw,
fail2ban în acțiune, unitățile systemd pornite efectiv.
