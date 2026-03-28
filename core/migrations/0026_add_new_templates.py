from django.db import migrations


TEMPLATES = [
    {
        "alias": "botezlumina",
        "titlu": "Botez Lumina",
        "categorie": "botez",
        "stil": "luxury",
        "descriere": "Invitație delicată pentru botez, cu tonuri roz pal, lavandă și auriu. Design cald și feminin, cu secțiuni dedicate ceremoniei și petrecerii.",
        "template_url": "botez_lumina.html",
        "pret": "0.00",
    },
    {
        "alias": "majoratroyal",
        "titlu": "Majorat Royal",
        "categorie": "majorat",
        "stil": "luxury",
        "descriere": "Invitație de majorat luxoasă, cu fundal bleumarin profund și accente aurii. Cifra 18 dominantă, tipografie Cinzel, eleganță regală.",
        "template_url": "majorat_royal.html",
        "pret": "0.00",
    },
    {
        "alias": "aniversaregarden",
        "titlu": "Aniversare Garden",
        "categorie": "aniversare",
        "stil": "modern",
        "descriere": "Invitație de aniversare cu stil garden party: verde salvie, crem și teracotă. Ilustrații botanice SVG, fonturi Jost și Nunito Sans.",
        "template_url": "aniversare_garden.html",
        "pret": "0.00",
    },
    {
        "alias": "nuntaminimalist",
        "titlu": "Nuntă Minimalist",
        "categorie": "nunta",
        "stil": "minimal",
        "descriere": "Invitație de nuntă ultra-minimalistă, alb-negru cu o singură linie de accent auriu. Ierarhie tipografică editorială, program timeline, fără elemente decorative.",
        "template_url": "nunta_minimalist.html",
        "pret": "0.00",
    },
    {
        "alias": "nuntaflorala",
        "titlu": "Nuntă Florală",
        "categorie": "nunta",
        "stil": "floral",
        "descriere": "Invitație romantică de nuntă cu borduri florale create prin CSS radial-gradient, tonuri roz prafuit și fildeș. Include secțiuni pentru nași, părinți și 3 locații.",
        "template_url": "nunta_florala.html",
        "pret": "0.00",
    },
]


def add_templates(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    for tpl in TEMPLATES:
        Templates.objects.update_or_create(
            alias=tpl["alias"],
            defaults={
                "titlu": tpl["titlu"],
                "categorie": tpl["categorie"],
                "stil": tpl["stil"],
                "descriere": tpl["descriere"],
                "template_url": tpl["template_url"],
                "pret": tpl["pret"],
            },
        )


def remove_templates(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    aliases = [tpl["alias"] for tpl in TEMPLATES]
    Templates.objects.filter(alias__in=aliases).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0025_invitatie_access_password_invitatieview"),
    ]

    operations = [
        migrations.RunPython(add_templates, remove_templates),
    ]
