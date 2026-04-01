from django.db import migrations


TEMPLATES = [
    # ── Botez ────────────────────────────────────────────────────────
    {
        "alias": "botezpearl",
        "titlu": "Botez Pearl",
        "categorie": "botez",
        "stil": "minimal",
        "descriere": (
            "Invitație de botez delicată cu paletă perle, roz pudrat și auriu cald. Tipografie Italiana + Jost, "
            "foto bebe în cerc, venues cu card-uri rotunjite și secțiune RSVP pe fundal închis. "
            "Perfectă pentru botezuri cu estetică soft, fine-art și elegantă."
        ),
        "template_url": "botez_pearl.html",
        "pret": "0.00",
    },
    {
        "alias": "boteznour",
        "titlu": "Botez Nour",
        "categorie": "botez",
        "stil": "modern",
        "descriere": (
            "Design aerian inspirat din cer și nori, cu albastru cer, alb cloud și auriu cald. "
            "Tipografie DM Serif Display + Nunito, nori animați CSS în hero, venue-uri în grid bicolor "
            "cu secțiunea petrecerii pe fundal întunecat. Ideal pentru botezuri cu temă celestă."
        ),
        "template_url": "botez_nour.html",
        "pret": "0.00",
    },
    # ── Majorat ──────────────────────────────────────────────────────
    {
        "alias": "majoratneon",
        "titlu": "Majorat Neon",
        "categorie": "majorat",
        "stil": "modern",
        "descriere": (
            "Invitație de majorat bold Gen-Z cu jet black, neon pink și electric purple gradient. "
            "Tipografie Space Grotesk, cifra 18 oversized cu text gradient, glow blobs animate, "
            "venue-uri cu bordură gradient. Cea mai energică alegere pentru petreceri de 18 ani."
        ),
        "template_url": "majorat_neon.html",
        "pret": "0.00",
    },
    {
        "alias": "majoratelegance",
        "titlu": "Majorat Elegance",
        "categorie": "majorat",
        "stil": "luxury",
        "descriere": (
            "Majorat editorial-luxury cu fundal negru, champagne și rose gold. Tipografie Cormorant Garamond, "
            "cifra 18 în outline pe hero, countdown bar champagne full-width. "
            "Pentru aniversări de 18 ani cu estetică premium, petreceri formale sau gala."
        ),
        "template_url": "majorat_elegance.html",
        "pret": "0.00",
    },
    # ── Aniversare ───────────────────────────────────────────────────
    {
        "alias": "aniversarebloom",
        "titlu": "Aniversare Bloom",
        "categorie": "aniversare",
        "stil": "floral",
        "descriere": (
            "Aniversare botanică caldă cu terracotta, verde forest și crem. Tipografie Playfair Display + Nunito, "
            "hero dark-forest cu emoji floral, venue-uri cu card-uri rotunjite și bordură stângă terracotta. "
            "Perfectă pentru aniversări de cuplu, petreceri în grădină sau cu temă botanică."
        ),
        "template_url": "aniversare_bloom.html",
        "pret": "0.00",
    },
    {
        "alias": "aniversarenoir",
        "titlu": "Aniversare Noir",
        "categorie": "aniversare",
        "stil": "luxury",
        "descriere": (
            "Aniversare dark-luxury cu charcoal, champagne și accente burgundy. Tipografie DM Serif Display + DM Sans, "
            "layout split-screen cu fotografie stânga și text dreapta, timeline minimalist pe fundal deschis. "
            "Ideală pentru aniversări importante (50, 60 ani), evenimente corporate sau aniversări de cuplu sofisticate."
        ),
        "template_url": "aniversare_noir.html",
        "pret": "0.00",
    },
]


def add_templates(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    for tpl in TEMPLATES:
        Templates.objects.update_or_create(
            alias=tpl["alias"],
            defaults={k: v for k, v in tpl.items() if k != "alias"},
        )


def remove_templates(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Templates.objects.filter(alias__in=[t["alias"] for t in TEMPLATES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0041_new_nunta_templates"),
    ]

    operations = [
        migrations.RunPython(add_templates, remove_templates),
    ]
