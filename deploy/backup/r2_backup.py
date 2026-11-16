"""Operații pe bucket-ul R2 de backup (boto3, din venv-ul aplicației).

    python r2_backup.py incarca <fisier> <cheie>
    python r2_backup.py descarca <cheie> <fisier>
    python r2_backup.py lista <prefix>
    python r2_backup.py ultimul <prefix>
    python r2_backup.py curata <prefix> --zile 14

Variabile (din .env): R2_ACCOUNT_ID, BACKUP_R2_BUCKET, BACKUP_R2_ACCESS_KEY_ID, BACKUP_R2_SECRET_ACCESS_KEY
— un token R2 SEPARAT de cel al aplicației, cu drepturi doar pe bucket-ul de backup.
BACKUP_DIR_LOCAL (doar pentru testarea scripturilor): un director local în locul bucket-ului R2.
"""
import argparse
import os
import shutil
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path


class Local:
    def __init__(self, radacina):
        self.radacina = Path(radacina)

    def incarca(self, fisier, cheie):
        tinta = self.radacina / cheie
        tinta.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(fisier, tinta)

    def descarca(self, cheie, fisier):
        shutil.copyfile(self.radacina / cheie, fisier)

    def lista(self, prefix):
        baza = self.radacina / prefix
        if not baza.exists():
            return []
        return sorted(
            ((str(p.relative_to(self.radacina)), datetime.fromtimestamp(p.stat().st_mtime, UTC))
             for p in baza.rglob("*") if p.is_file()), key=lambda x: x[1])

    def sterge(self, cheie):
        (self.radacina / cheie).unlink()


class R2:
    def __init__(self):
        import boto3
        self.bucket = os.environ["BACKUP_R2_BUCKET"]
        self.s3 = boto3.client(
            "s3", endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
            aws_access_key_id=os.environ["BACKUP_R2_ACCESS_KEY_ID"],
            aws_secret_access_key=os.environ["BACKUP_R2_SECRET_ACCESS_KEY"], region_name="auto")

    def incarca(self, fisier, cheie):
        self.s3.upload_file(str(fisier), self.bucket, cheie)

    def descarca(self, cheie, fisier):
        self.s3.download_file(self.bucket, cheie, str(fisier))

    def lista(self, prefix):
        obiecte = []
        for pagina in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.bucket, Prefix=prefix):
            obiecte += [(o["Key"], o["LastModified"]) for o in pagina.get("Contents", [])]
        return sorted(obiecte, key=lambda x: x[1])

    def sterge(self, cheie):
        self.s3.delete_object(Bucket=self.bucket, Key=cheie)


def main(argv=None):
    p = argparse.ArgumentParser(description="Backup-uri în R2")
    sub = p.add_subparsers(dest="comanda", required=True)
    s = sub.add_parser("incarca")
    s.add_argument("fisier")
    s.add_argument("cheie")
    s = sub.add_parser("descarca")
    s.add_argument("cheie")
    s.add_argument("fisier")
    sub.add_parser("lista").add_argument("prefix")
    sub.add_parser("ultimul").add_argument("prefix")
    s = sub.add_parser("curata")
    s.add_argument("prefix")
    s.add_argument("--zile", type=int, default=14)
    a = p.parse_args(argv)

    stocare = Local(os.environ["BACKUP_DIR_LOCAL"]) if os.environ.get("BACKUP_DIR_LOCAL") else R2()
    if a.comanda == "incarca":
        stocare.incarca(a.fisier, a.cheie)
    elif a.comanda == "descarca":
        stocare.descarca(a.cheie, a.fisier)
    elif a.comanda == "lista":
        for cheie, data in stocare.lista(a.prefix):
            print(f"{data:%Y-%m-%d %H:%M}  {cheie}")
    elif a.comanda == "ultimul":
        obiecte = stocare.lista(a.prefix)
        if not obiecte:
            print(f"Niciun backup sub {a.prefix}", file=sys.stderr)
            return 1
        print(obiecte[-1][0])
    elif a.comanda == "curata":
        obiecte = stocare.lista(a.prefix)
        limita = datetime.now(UTC) - timedelta(days=a.zile)
        vechi = [cheie for cheie, data in obiecte if data < limita]
        if len(vechi) == len(obiecte):
            vechi = vechi[:-1]  # niciodată nu ștergem și ultimul backup existent
        for cheie in vechi:
            stocare.sterge(cheie)
        print(f"Șterse {len(vechi)} backup-uri mai vechi de {a.zile} zile; rămân {len(obiecte) - len(vechi)}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
