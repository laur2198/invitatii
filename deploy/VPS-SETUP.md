# Setup VPS — Fiori Uniti (Hetzner, Ubuntu 24.04 LTS)

O singură mașină, două instanțe: **prod** (`fioriuniti.ro`) și **staging** (`staging.fioriuniti.ro`), fiecare cu
baza, Redis-ul (altă bază numerică), bucket-urile R2 și `.env`-ul ei.

```
/srv/fioriuniti/<instanta>/      instanta = prod | staging
├── app/        clona git (deploy/ e aici)
├── venv/       Python
├── stare/      celerybeat-schedule
├── .env        secretele instanței (600, owner fiori)
└── release.env SENTRY_RELEASE (scris de deploy.sh)
```

Înainte de pasul 1: conturile și cheile din `CE_FACE_LAURENTIU.md` (pașii 1–6). Comenzile de mai jos rulează
ca root (pașii 1–3), apoi ca adminul tău cu `sudo`.

## 1. Sistemul

```bash
apt update && apt full-upgrade -y
apt install -y unattended-upgrades && dpkg-reconfigure -plow unattended-upgrades   # actualizări de securitate automate
timedatectl set-timezone Europe/Bucharest
fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
```

## 2. Utilizatori

- **`laurentiu`**: adminul. Intră prin SSH cu cheie și are sudo.
- **`fiori`**: rulează aplicația. Nu are shell, SSH sau sudo.

```bash
adduser laurentiu && usermod -aG sudo laurentiu
install -d -m 700 -o laurentiu -g laurentiu /home/laurentiu/.ssh
cp /root/.ssh/authorized_keys /home/laurentiu/.ssh/ && chown laurentiu: /home/laurentiu/.ssh/authorized_keys
adduser --system --group --home /srv/fioriuniti --shell /usr/sbin/nologin fiori
```

## 3. SSH doar cu cheie, fără root; fail2ban

```bash
cp deploy/securitate/sshd-fioriuniti.conf /etc/ssh/sshd_config.d/10-fioriuniti.conf   # verifică AllowUsers
sshd -t && systemctl reload ssh
```

**Înainte să închizi sesiunea de root**, deschide o a doua sesiune: `ssh laurentiu@IP`, apoi `sudo -v`. Dacă nu
merge, repari din prima sesiune. Din acest punct `root` nu mai intră prin SSH și nu mai există parole SSH.

```bash
apt install -y fail2ban
cp deploy/securitate/fail2ban-jail.local /etc/fail2ban/jail.local
systemctl enable --now fail2ban && fail2ban-client status sshd
```

## 4. Firewall (ufw)

Portul **443 e deschis doar pentru IP-urile Cloudflare**. Le adaugă `cloudflare-ip.sh` la pasul 10, iar tot ce
nu trece prin Cloudflare e refuzat. Portul 80 nu e necesar: redirecționarea HTTP→HTTPS o face Cloudflare
(„Always Use HTTPS”).

```bash
ufw default deny incoming && ufw default allow outgoing
ufw limit OpenSSH          # (opțional: ufw allow from <IP-ul tău fix> to any port 22)
ufw enable
```

## 5. Pachete

```bash
apt install -y postgresql-16 redis-server nginx python3.12-venv python3-dev git age curl
```

## 6. PostgreSQL 16

```bash
sudo -u postgres psql <<'SQL'
CREATE ROLE fioriuniti_prod    LOGIN PASSWORD '<parolă lungă, din password manager>';
CREATE ROLE fioriuniti_staging LOGIN PASSWORD '<altă parolă>';
CREATE DATABASE fioriuniti_prod    OWNER fioriuniti_prod;
CREATE DATABASE fioriuniti_staging OWNER fioriuniti_staging;
SQL
```

Postgres ascultă implicit doar pe `localhost`, cu autentificare `scram-sha-256`; așa rămâne.

## 7. Redis

Cache-ul și brokerul Celery folosesc același Redis, pe baze diferite: prod 0/1, staging 2/3. Politica
`volatile-lru` scoate doar cheile cu expirare (cache-ul), deci nu atinge niciodată cozile Celery.

```bash
cat >> /etc/redis/redis.conf <<'EOF'
bind 127.0.0.1 -::1
requirepass <parolă lungă>
maxmemory 512mb
maxmemory-policy volatile-lru
EOF
systemctl restart redis-server
```

În `.env`: `REDIS_URL=redis://:<parola>@127.0.0.1:6379/0` și `CELERY_BROKER_URL=redis://:<parola>@127.0.0.1:6379/1`.

## 8. Codul (pentru fiecare instanță)

Clona folosește un **deploy key read-only** din GitHub (`CE_FACE_LAURENTIU.md`, pasul 9).

```bash
I=prod      # apoi I=staging
install -d -o fiori -g fiori -m 755 /srv/fioriuniti /srv/fioriuniti/$I
install -d -o fiori -g fiori -m 750 /srv/fioriuniti/$I/stare
sudo -u fiori git clone git@github.com:laur2198/invitatii.git /srv/fioriuniti/$I/app
sudo -u fiori python3.12 -m venv /srv/fioriuniti/$I/venv
sudo -u fiori install -d -m 755 /srv/fioriuniti/$I/app/logs
sudo -u fiori install -m 600 /srv/fioriuniti/$I/app/.env.example /srv/fioriuniti/$I/.env
sudo -u fiori nano /srv/fioriuniti/$I/.env
```

În `.env` completezi valorile din `CE_FACE_LAURENTIU.md`, plus:

| Variabilă | prod | staging |
|---|---|---|
| `DJANGO_SETTINGS_MODULE` | `proiect.settings.prod` | `proiect.settings.staging` |
| `GUNICORN_PORT` | `8000` | `8001` |
| `GUNICORN_WORKERS` | `3` | `2` |
| `ALLOWED_HOSTS` | `fioriuniti.ro,www.fioriuniti.ro` | `staging.fioriuniti.ro` |
| `SITE_URL` | `https://fioriuniti.ro` | `https://staging.fioriuniti.ro` |
| `DEBUG` | `False` | `False` |

Permisiunile contează. nginx (`www-data`) trebuie să poată citi `app/staticfiles/`, deci `/srv/fioriuniti`,
`<instanta>` și `app` rămân `755`. `.env` rămâne `600`.

## 9. Serviciile systemd

```bash
cp /srv/fioriuniti/prod/app/deploy/systemd/* /etc/systemd/system/
systemctl daemon-reload
for I in prod staging; do
  systemctl enable fioriuniti-web@$I fioriuniti-worker@$I fioriuniti-beat@$I
  systemctl enable --now fioriuniti-backup@$I.timer
done
systemctl enable --now cloudflare-ip.timer
```

Pornirea propriu-zisă se face la primul deploy (pasul 11).

## 10. nginx + certificatul Cloudflare Origin

```bash
install -d -m 755 /etc/ssl/cloudflare
nano /etc/ssl/cloudflare/fioriuniti.ro.pem     # „Origin Certificate” din Cloudflare
nano /etc/ssl/cloudflare/fioriuniti.ro.key     # cheia privată a certificatului
chmod 600 /etc/ssl/cloudflare/fioriuniti.ro.key
cp /srv/fioriuniti/prod/app/deploy/nginx/fioriuniti-proxy.conf /etc/nginx/snippets/
cp /srv/fioriuniti/prod/app/deploy/nginx/fioriuniti.conf /etc/nginx/sites-available/fioriuniti
ln -s /etc/nginx/sites-available/fioriuniti /etc/nginx/sites-enabled/ && rm -f /etc/nginx/sites-enabled/default
/srv/fioriuniti/prod/app/deploy/scripts/cloudflare-ip.sh   # creează snippets/cloudflare-real-ip.conf + regulile ufw pe 443
nginx -t && systemctl reload nginx
ufw status        # 443/tcp ALLOW pentru fiecare interval Cloudflare, comentat „cloudflare”
```

Jurnalele nginx au IP-uri reale și se rotesc zilnic. Retenția e de 14 zile (date personale), setată din
`/etc/logrotate.d/nginx` cu `rotate 14`.

## 11. Primul deploy

```bash
sudo /srv/fioriuniti/prod/app/deploy/deploy.sh prod
sudo -u fiori env ENV_DIR=/srv/fioriuniti/prod DJANGO_SETTINGS_MODULE=proiect.settings.prod \
     /srv/fioriuniti/prod/venv/bin/python /srv/fioriuniti/prod/app/manage.py loaddata plans
sudo -u fiori env ENV_DIR=/srv/fioriuniti/prod DJANGO_SETTINGS_MODULE=proiect.settings.prod \
     /srv/fioriuniti/prod/venv/bin/python /srv/fioriuniti/prod/app/manage.py createsuperuser
```

Ce face `deploy.sh`:
- aduce codul (git), apoi rulează pip, `check --deploy`, `migrate` și `collectstatic`;
- repornește web, worker și beat;
- interoghează `/healthz/` și oprește deploy-ul cu eroare dacă răspunsul nu e 200.

Deploy-urile următoare sunt la fel. Pentru staging pe un branch: `sudo .../deploy.sh staging <branch>`.

## 12. Backup și restaurare

**Backup-ul** e automat: zilnic la 03:15, pentru ambele instanțe (`fioriuniti-backup@<i>.timer`).

1. `pg_dump` face copia bazei.
2. Copia e criptată cu `age`, folosind **cheia publică** din `BACKUP_AGE_DESTINATAR`.
3. Fișierul criptat urcă în bucket-ul R2 de backup.
4. Copiile mai vechi de 14 zile sunt șterse; ultima copie nu se șterge niciodată.

Cheia **privată** nu e pe server.

```bash
systemctl start fioriuniti-backup@prod.service && journalctl -u fioriuniti-backup@prod -n 5
sudo -u fiori env $(sudo cat /srv/fioriuniti/prod/.env | grep -E '^(R2_ACCOUNT_ID|BACKUP_R2_)' | xargs) \
     /srv/fioriuniti/prod/venv/bin/python /srv/fioriuniti/prod/app/deploy/backup/r2_backup.py lista postgres/prod/
```

**Restaurarea** se face într-o bază NOUĂ; baza curentă nu e atinsă.

1. Copiezi cheia privată age din password manager într-un fișier temporar din RAM:
   `nano /dev/shm/cheie-age.txt`.
2. Rulezi restaurarea. Scriptul șterge cheia cu `shred` la final.
   ```bash
   sudo /srv/fioriuniti/prod/app/deploy/backup/restaurare.sh prod ultimul /dev/shm/cheie-age.txt
   ```
3. Scriptul afișează baza nouă (`fioriuniti_prod_restaurare_<data>`) și numărătorile: migrații, invitații,
   utilizatori.
4. Ca să treci aplicația pe baza restaurată (doar la un incident real):
   - oprești web, worker și beat;
   - schimbi numele bazei în `DATABASE_URL` din `.env`;
   - rulezi `systemctl start fioriuniti-web@prod fioriuniti-worker@prod fioriuniti-beat@prod`;
   - verifici `/healthz/`.

**Testul de restaurare e obligatoriu înainte de lansare**, cu cheia din password manager (`CE_FACE_LAURENTIU.md`,
pasul 13). Data testului se trece în `CREIER.md`.

## 13. Monitorizare

- **UptimeRobot**: `https://fioriuniti.ro/healthz/` la 5 minute (200 = ok; 503 spune ce dependență a căzut).
- **Sentry**: erorile din Django și Celery. Mediul (`environment`) e `prod` sau `staging`, iar `release` e
  commit-ul activ.
- **Pe server**:
  - `journalctl -u fioriuniti-web@prod -f`;
  - `journalctl -u fioriuniti-worker@prod`;
  - `/srv/fioriuniti/prod/app/logs/`;
  - încălcările CSP, cu `grep "CSP încălcare" .../logs/general.log`.

## 14. Întreținere

| Când | Ce |
|---|---|
| automat | actualizări de securitate (unattended-upgrades); lista Cloudflare (zilnic); backup (zilnic) |
| lunar | `apt full-upgrade` + reboot planificat; verifici că backup-urile apar în R2 |
| trimestrial | test de restaurare (pasul 12) |
