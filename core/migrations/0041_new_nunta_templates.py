from django.db import migrations


TEMPLATES = [
    {
        "alias": "velvetivory",
        "titlu": "Velvet Ivory",
        "categorie": "nunta",
        "stil": "luxury",
        "descriere": (
            "Invitație de nuntă editorial-luxury cu hero întunecat, tipografie Cormorant Garamond "
            "și accente auriu șampanie. Countdown animat, secțiuni pentru nași, familii și galerie "
            "de cuplu. Idealã pentru nunți cu estetică premium și locații de lux."
        ),
        "template_url": "velvet_ivory.html",
        "pret": "0.00",
    },
    {
        "alias": "sagebotanical",
        "titlu": "Sage Botanical",
        "categorie": "nunta",
        "stil": "floral",
        "descriere": (
            "Design romantic botanical cu verde salvie profund și crem cald. Tipografie Playfair Display, "
            "fotografii de cuplu în ramă ovală, timeline cu iconițe și card RSVP alb pe fundal tinted. "
            "Potrivit pentru nunți în grădină, locații rustice sau cu temă botanică."
        ),
        "template_url": "sage_botanical.html",
        "pret": "0.00",
    },
    {
        "alias": "celestialmidnight",
        "titlu": "Celestial Midnight",
        "categorie": "nunta",
        "stil": "luxury",
        "descriere": (
            "Invitație de nuntă dark-luxury cu fundal midnight navy și stele animate CSS. Tipografie Cinzel "
            "și EB Garamond, countdown dramatic, timeline în coloane. Ideală pentru nunți de seară, cu lumânări "
            "și atmosferă celestă."
        ),
        "template_url": "celestial_midnight.html",
        "pret": "0.00",
    },
    {
        "alias": "rivierablush",
        "titlu": "Riviera Blush",
        "categorie": "nunta",
        "stil": "modern",
        "descriere": (
            "Layout split-screen mediteranean cu terracotta caldă și blush. Tipografie Fraunces italic, "
            "hero asimetric cu fotografia miresei, program în card-uri colorate, RSVP în layout cu două coloane. "
            "Perfect pentru nunți de vară, la malul mării sau în Toscana."
        ),
        "template_url": "riviera_blush.html",
        "pret": "0.00",
    },
    {
        "alias": "editorialnoir",
        "titlu": "Editorial Noir",
        "categorie": "nunta",
        "stil": "minimal",
        "descriere": (
            "Ultra-minimalist editorial, negru pe alb cu accente burgundy. Tipografie Libre Baskerville și "
            "Space Grotesk, numere romane pentru program, countdown în bandă full-width. "
            "Cea mai sofisticată alegere pentru cupluri cu gust editorial și estetic."
        ),
        "template_url": "editorial_noir.html",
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
        ("core", "0040_articolblog_seed"),
    ]

    operations = [
        migrations.RunPython(add_templates, remove_templates),
    ]
