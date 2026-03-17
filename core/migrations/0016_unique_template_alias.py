from django.db import migrations, models
from django.db.models import Q


def dedupe_belvedere_alias(apps, schema_editor):
    Template = apps.get_model("core", "Templates")
    synonyms = ["belvederenocturn", "belvedere-nocturn"]
    canonical = Template.objects.filter(alias="belvedere_nocturn").first()

    if not canonical:
        canonical = (
            Template.objects.filter(alias__in=synonyms)
            .order_by("pk")
            .first()
        )
        if canonical:
            canonical.alias = "belvedere_nocturn"
            canonical.save(update_fields=["alias"])

    Template.objects.filter(alias__in=synonyms).exclude(
        pk=getattr(canonical, "pk", None)
    ).delete()

    aliases = (
        Template.objects.exclude(alias="")
        .values_list("alias", flat=True)
        .distinct()
    )
    for alias in aliases:
        rows = list(
            Template.objects.filter(alias=alias).order_by("pk")
        )
        if not rows:
            continue
        keeper = rows[0]
        Template.objects.filter(alias=alias).exclude(pk=keeper.pk).delete()


def reverse_noop(apps, schema_editor):
    # Nothing to restore once duplicates are removed.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0015_contactrequest"),
    ]

    operations = [
        migrations.RunPython(dedupe_belvedere_alias, reverse_noop),
        migrations.AddConstraint(
            model_name="templates",
            constraint=models.UniqueConstraint(
                condition=~Q(alias=""),
                fields=("alias",),
                name="unique_template_alias",
            ),
        ),
    ]
