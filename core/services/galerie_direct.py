"""Servicii: upload direct din browser în R2 (S8) — fișierul nu mai trece prin server.

1. Inițiere: dreptul de upload e verificat în view (organizator / invitat cu token + Turnstile); aici: tipul
   declarat, mărimea (poze ≤ 25 MB, video ≤ 500 MB), cota pachetului și numărul de fișiere. Se creează rânduri
   în starea „incarcare” — rezervă spațiul în cotă — și se întorc URL-uri semnate (1 h): un PUT simplu până la
   25 MB, multipart cu părți de 10 MB peste (R2 cere părți egale, în afară de ultima).
2. Browserul urcă direct în bucket-ul privat (CORS: deploy/CE_FACE_LAURENTIU.md).
3. Confirmare: serverul închide multipart-ul și citește mărimea REALĂ din R2. Un fișier care nu corespunde
   (mărime diferită de cea declarată, peste limită) e șters. Apoi „procesare” → validarea după conținut (B56)
   și varianta web, în fundal (galerie_procesare). Semnătura URL-ului nu e singura barieră: tot ce contează se
   verifică pe server, după upload.
4. Uploadurile neconfirmate în 24 h (abandonate) sunt șterse zilnic (`curata_abandonate`, Celery beat), iar
   multipart-urile neterminate le închide regula de lifecycle din R2.

Disponibil doar când zona privată e pe S3/R2 (`activ()`); local (disc) rămâne upload-ul prin server.
"""
import contextlib
import logging
import math
import uuid
from dataclasses import dataclass
from datetime import timedelta

from botocore.exceptions import BotoCoreError, ClientError
from django.core.exceptions import SuspiciousFileOperation
from django.core.files.storage import storages
from django.db import transaction
from django.utils import timezone
from storages.backends.s3 import S3Storage

from core.models import GalleryMedia, Invitatie
from core.services import pachete
from core.tasks import proceseaza_media, programeaza

from .galerie import (
    GALLERY_ALLOWED_TYPES,
    GALLERY_ALLOWED_VIDEO_TYPES,
    GALLERY_MAX_FILE_SIZE,
    GALLERY_MAX_FILES_PER_REQUEST,
    GALLERY_MAX_MEDIA_PER_INVITATION,
    _serialize_gallery_media,
)
from .galerie_upload import MESAJ_EXPIRATA, curata_text
from .pastrare_galerie import galerie_expirata

logger = logging.getLogger(__name__)

MB = 1024 * 1024
LIMITA_POZA = GALLERY_MAX_FILE_SIZE  # 25 MB
LIMITA_VIDEO = 500 * MB
PRAG_MULTIPART = 25 * MB             # peste: multipart (o parte pierdută pe 4G se reia singură, nu tot fișierul)
PARTE = 10 * MB
EXPIRA_URL = 3600
ABANDONAT_DUPA = timedelta(hours=24)
EROARE_STOCARE = (BotoCoreError, ClientError)
MESAJ_STOCARE = "Stocarea nu răspunde. Încearcă din nou în câteva minute."


class Refuz(Exception):
    """Cererea întreagă e refuzată (mesajul ajunge la utilizator)."""


@dataclass
class Autor:
    """Cine încarcă: organizatorul (token None) sau un invitat (tokenul lui de acces)."""
    owner: object
    token: object = None
    uploader_name: str = ""
    caption: str = ""
    approved: bool | None = None
    verifica_numarul: bool = True


def activ() -> bool:
    return isinstance(storages["privat"], S3Storage)


def _stocare():
    return storages["privat"]


def _client():
    return _stocare().connection.meta.client


def _bucket() -> str:
    return _stocare().bucket_name


def _semneaza(operatie: str, **params) -> str:
    return _client().generate_presigned_url(
        operatie, Params={"Bucket": _bucket(), **params}, ExpiresIn=EXPIRA_URL)


# ── Inițiere ───────────────────────────────────────────────────────────────

def _valideaza(meta) -> tuple[dict | None, str | None]:
    """(fișierul curățat, None) sau (None, eroarea pentru fișierul acesta)."""
    if not isinstance(meta, dict):
        return None, "Fișier invalid."
    nume = curata_text(str(meta.get("name") or ""), max_length=200) or "fisier"
    tip = str(meta.get("type") or "").lower()
    try:
        marime = int(meta.get("size") or 0)
    except (TypeError, ValueError):
        marime = 0
    if tip not in GALLERY_ALLOWED_TYPES:
        return None, f"{nume}: format neacceptat ({tip or 'necunoscut'})."
    video = tip in GALLERY_ALLOWED_VIDEO_TYPES
    limita = LIMITA_VIDEO if video else LIMITA_POZA
    if marime <= 0:
        return None, f"{nume}: fișierul e gol."
    if marime > limita:
        return None, f"{nume}: fișierul depășește limita de {limita // MB} MB."
    tip_media = GalleryMedia.TYPE_VIDEO if video else GalleryMedia.TYPE_PHOTO
    return {"nume": nume, "tip": tip, "marime": marime, "media_type": tip_media}, None


def _verifica_cererea(invitatie, fisiere: list, autor: Autor) -> None:
    if galerie_expirata(invitatie):
        raise Refuz(MESAJ_EXPIRATA)
    if autor.verifica_numarul:
        existente = GalleryMedia.toate.filter(invitation=invitatie).exclude(stare=GalleryMedia.STARE_RESPINS)
        if existente.count() + len(fisiere) > GALLERY_MAX_MEDIA_PER_INVITATION:
            raise Refuz("Galeria a atins limita maximă de fișiere.")
    # B12: spațiul inclus în pachet; rândurile „incarcare” sunt deja rezervate în cotă
    if sum(f["marime"] for f in fisiere) > pachete.spatiu_galerie_ramas(invitatie):
        raise Refuz("Galeria a atins spațiul inclus în pachet.")


def _cheie(invitatie, nume: str) -> str:
    """Numele obiectului în bucket: unic (fără HEAD de verificare), sub prefixul galeriei invitației."""
    try:
        sigur = _stocare().get_valid_name(nume)
    except SuspiciousFileOperation:  # nume doar din caractere nepermise (ex. „%%%”)
        sigur = "fisier"
    return "/".join(("gallery", str(invitatie.pk), f"{uuid.uuid4().hex[:12]}-{sigur}"))


def _instructiuni(media, tip: str) -> dict:
    """Ce trebuie să facă browserul: un PUT simplu sau PUT-uri pe părți (multipart)."""
    cheie = media.file.name
    if media.size <= PRAG_MULTIPART:
        url = _semneaza("put_object", Key=cheie, ContentType=tip)
        return {"id": media.pk, "metoda": "put", "url": url, "headers": {"Content-Type": tip}}
    media.upload_id = _client().create_multipart_upload(Bucket=_bucket(), Key=cheie, ContentType=tip)["UploadId"]
    media.save(update_fields=["upload_id"])
    numar = math.ceil(media.size / PARTE)
    urls = [_semneaza("upload_part", Key=cheie, UploadId=media.upload_id, PartNumber=n) for n in range(1, numar + 1)]
    return {"id": media.pk, "metoda": "multipart", "parte": PARTE, "urls": urls}


def initiaza(invitatie, fisiere_meta, autor: Autor) -> tuple[list, list]:
    """Rezervă fișierele valide și întoarce (instrucțiunile de upload, erorile pe fișier). Ridică `Refuz`."""
    if not isinstance(fisiere_meta, list) or not fisiere_meta:
        raise Refuz("Nu ai selectat fișiere.")
    if len(fisiere_meta) > GALLERY_MAX_FILES_PER_REQUEST:
        raise Refuz(f"Se pot încărca cel mult {GALLERY_MAX_FILES_PER_REQUEST} fișiere simultan.")
    valide, erori = [], []
    for index, meta in enumerate(fisiere_meta):
        fisier, eroare = _valideaza(meta)
        (erori.append(eroare) if eroare else valide.append({**fisier, "index": index}))
    if not valide:
        return [], erori
    instructiuni = []
    try:
        with transaction.atomic():
            # cota se verifică sub blocarea invitației: două inițieri simultane nu pot depăși împreună cota
            Invitatie.objects.select_for_update().filter(pk=invitatie.pk).first()
            _verifica_cererea(invitatie, valide, autor)
            for f in valide:
                extra = {} if autor.approved is None else {"approved": autor.approved}
                media = GalleryMedia.toate.create(
                    invitation=invitatie, owner=autor.owner, file=_cheie(invitatie, f["nume"]),
                    original_name=f["nume"][:255], media_type=f["media_type"], size=f["marime"],
                    caption=autor.caption, uploader_name=autor.uploader_name, access_token=autor.token,
                    stare=GalleryMedia.STARE_INCARCARE, **extra,
                )
                # „index” = poziția în lista trimisă de browser (așa leagă instrucțiunea de fișierul lui)
                instructiuni.append({**_instructiuni(media, f["tip"]), "index": f["index"]})
    except EROARE_STOCARE:
        logger.exception("Upload direct: inițierea în R2 a eșuat (invitația %s)", invitatie.pk)
        raise Refuz(MESAJ_STOCARE) from None
    return instructiuni, erori


# ── Confirmare / anulare ────────────────────────────────────────────────────

def _parti(parti, media) -> list | None:
    """Lista de părți trimisă de browser, validată: [{PartNumber: 1..N, ETag: str}] în ordine."""
    if not isinstance(parti, list) or not parti:
        return None
    numar = math.ceil(media.size / PARTE)
    curate = []
    for i, p in enumerate(parti, start=1):
        if not isinstance(p, dict) or p.get("PartNumber") != i or not isinstance(p.get("ETag"), str):
            return None
        curate.append({"PartNumber": i, "ETag": p["ETag"][:100]})
    return curate if len(curate) == numar else None


def _sterge_obiectul(media) -> None:
    client, bucket = _client(), _bucket()
    if media.upload_id:
        with contextlib.suppress(ClientError):  # deja închis / expirat
            client.abort_multipart_upload(Bucket=bucket, Key=media.file.name, UploadId=media.upload_id)
    client.delete_object(Bucket=bucket, Key=media.file.name)


def anuleaza(media) -> None:
    """Upload abandonat sau refuzat: obiectul (și multipart-ul deschis) din R2, apoi rândul."""
    _sterge_obiectul(media)
    media.delete()


def _finalizeaza(media, parti) -> str | None:
    """Închide upload-ul și verifică obiectul din R2. None dacă e în regulă, altfel motivul refuzului."""
    client, bucket, cheie = _client(), _bucket(), media.file.name
    if media.upload_id:
        curate = _parti(parti, media)
        if curate is None:
            return "lista de părți e incompletă"
        try:
            client.complete_multipart_upload(Bucket=bucket, Key=cheie, UploadId=media.upload_id,
                                             MultipartUpload={"Parts": curate})
        except ClientError as eroare:
            return f"multipart refuzat de stocare ({eroare.response.get('Error', {}).get('Code')})"
    try:
        marime = client.head_object(Bucket=bucket, Key=cheie)["ContentLength"]
    except ClientError:
        return "fișierul nu a ajuns în stocare"
    if marime != media.size:
        return f"mărimea reală ({marime}) diferă de cea declarată ({media.size})"
    return None


def confirma(media, parti=None) -> tuple[dict | None, str | None]:
    """(elementul serializat, None) dacă fișierul a ajuns întreg; (None, eroarea) altfel — și atunci e șters.
    Ridică `Refuz` dacă stocarea nu răspunde (rândul rămâne, se poate reîncerca)."""
    try:
        motiv = _finalizeaza(media, parti)
        if motiv:
            logger.warning("Upload direct refuzat (media %s): %s", media.pk, motiv)
            anuleaza(media)
            return None, f"{media.original_name}: fișierul nu s-a încărcat corect. Încearcă din nou."
    except BotoCoreError:
        logger.exception("Upload direct: confirmarea în R2 a eșuat (media %s)", media.pk)
        raise Refuz(MESAJ_STOCARE) from None
    media.upload_id = ""
    media.stare = GalleryMedia.STARE_PROCESARE
    media.save(update_fields=["upload_id", "stare"])
    programeaza(proceseaza_media, media.pk)  # validarea după conținut (B56) și varianta web, în fundal
    return _serialize_gallery_media(media, media.invitation), None


def ale_autorului(invitatie, autor: Autor, ids) -> list:
    """Rândurile „incarcare” ale acestui autor, din lista de id-uri — niciodată ale altcuiva."""
    if not isinstance(ids, list):
        return []
    ids = [i for i in ids if isinstance(i, int)][:GALLERY_MAX_FILES_PER_REQUEST]
    qs = GalleryMedia.toate.filter(invitation=invitatie, pk__in=ids, stare=GalleryMedia.STARE_INCARCARE)
    qs = qs.filter(access_token=autor.token) if autor.token else qs.filter(owner=autor.owner,
                                                                           access_token__isnull=True)
    return list(qs.select_related("invitation", "owner"))


# ── Curățenie (Celery beat, zilnic) ─────────────────────────────────────────

def curata_abandonate(acum=None) -> int:
    """Șterge uploadurile neconfirmate de peste 24 h (obiect + rând) — eliberează cota rezervată."""
    if not activ():
        return 0
    limita = (acum or timezone.now()) - ABANDONAT_DUPA
    sterse = 0
    for media in GalleryMedia.toate.filter(stare=GalleryMedia.STARE_INCARCARE, created_at__lt=limita):
        try:
            anuleaza(media)
            sterse += 1
        except EROARE_STOCARE:
            logger.exception("Upload direct: curățarea a eșuat (media %s); se reîncearcă mâine", media.pk)
    if sterse:
        logger.info("Upload direct: %s uploaduri abandonate șterse", sterse)
    return sterse
