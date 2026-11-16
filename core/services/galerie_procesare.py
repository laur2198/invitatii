"""Servicii: procesarea unui fișier din galerie, după ce a ajuns în stocare (S8).

1. Tipul real, după conținut (primii octeți — B56), nu după `content_type` trimis de browser. Un fișier care nu e
   ce pretinde (ex. HTML/SVG declarat `image/jpeg`) e RESPINS și șters din stocare.
2. Pozele: deschise cu Pillow (și HEIC/HEIF de pe iPhone, prin pillow-heif) → varianta web: JPEG de max. 2048 px
   pe latura lungă, orientată corect, FĂRĂ EXIF (deci fără coordonatele GPS ale telefonului). Originalul rămâne
   neatins (ZIP-ul și descărcarea îl dau pe el).
3. Video (MP4 / MOV): doar validarea containerului; fără transcodare, se servește originalul.
4. Abia apoi `stare = gata` → fișierul apare în galerie.
"""
import io
import logging

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

register_heif_opener()
logger = logging.getLogger(__name__)

LATURA_WEB = 2048
CALITATE_WEB = 82
OCTETI_CITITI = 64

# Brand-uri ISO-BMFF (cutia `ftyp`, octeții 8–12)
BRANDURI_HEIF = {b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"mif1", b"msf1", b"avif"}
BRANDURI_VIDEO = {b"isom", b"iso2", b"iso4", b"iso5", b"iso6", b"mp41", b"mp42", b"avc1", b"M4V ", b"qt  ",
                  b"3gp4", b"3gp5", b"dash", b"MSNV"}


def detecteaza_tip(cap: bytes) -> str | None:
    """'photo', 'video' sau None (necunoscut / nepermis), după semnătura fișierului."""
    if cap.startswith(b"\xff\xd8\xff") or cap.startswith(b"\x89PNG\r\n\x1a\n"):
        return "photo"
    if cap[:4] == b"RIFF" and cap[8:12] == b"WEBP":
        return "photo"
    if cap[4:8] == b"ftyp":
        brand = cap[8:12]
        if brand in BRANDURI_HEIF:
            return "photo"
        if brand in BRANDURI_VIDEO:
            return "video"
    return None


def _citeste_cap(media) -> bytes:
    stocare = media.file.storage
    bucket = getattr(stocare, "bucket_name", None)
    if bucket:  # R2: doar primii octeți (S3File ar descărca tot obiectul — până la 500 MB la video)
        raspuns = stocare.connection.meta.client.get_object(
            Bucket=bucket, Key=media.file.name, Range=f"bytes=0-{OCTETI_CITITI - 1}")
        return raspuns["Body"].read()
    with media.file.open("rb") as fisier:
        return fisier.read(OCTETI_CITITI)


def _varianta_web(media) -> None:
    with media.file.open("rb") as fisier:
        img = Image.open(fisier)
        img.load()
    media.width, media.height = img.size
    img = ImageOps.exif_transpose(img)  # orientarea din EXIF, aplicată înainte să aruncăm EXIF-ul
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img.thumbnail((LATURA_WEB, LATURA_WEB), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=CALITATE_WEB, optimize=True, progressive=True)  # fără exif=
    nume = media.file.name.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    media.fisier_web.save(f"{nume}-web.jpg", ContentFile(buf.getvalue()), save=False)


def respinge(media, motiv: str) -> None:
    """Fișierul nu e ce pretinde: se șterge din stocare, rămâne doar rândul marcat (pentru jurnal)."""
    logger.warning("Galerie: fișier respins (media %s): %s", media.pk, motiv)
    if media.file:
        media.file.delete(save=False)
    media.stare = media.STARE_RESPINS
    media.save(update_fields=["file", "stare"])


def proceseaza(media) -> str:
    """Validează și pregătește fișierul; întoarce starea finală (gata / respins)."""
    if media.stare not in (media.STARE_PROCESARE, media.STARE_INCARCARE):
        return media.stare
    tip = detecteaza_tip(_citeste_cap(media))
    if tip is None or tip != media.media_type:
        respinge(media, f"tip declarat {media.media_type}, detectat {tip}")
        return media.STARE_RESPINS
    if tip == media.TYPE_PHOTO:
        try:
            _varianta_web(media)
        except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as eroare:
            respinge(media, f"imagine invalidă: {eroare}")
            return media.STARE_RESPINS
    media.stare = media.STARE_GATA
    media.save(update_fields=["fisier_web", "width", "height", "stare"])
    return media.STARE_GATA
