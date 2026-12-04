from io import BytesIO
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw
from studio.models import Brief, Category


def plan(variant, finished):
    canvas = Image.new("RGB", (880, 440), "#e8e4da")
    draw = ImageDraw.Draw(canvas)
    wall = "#3e4540"
    palette = [("#c1c8b3", "#ba9077"), ("#c8af97", "#8ba3a0")]
    sofa, rug = palette[variant % 2]
    draw.rectangle((82, 48, 792, 388), fill="#faf7ed", outline=wall, width=8)
    draw.line((520, 48, 520, 250), fill=wall, width=7)
    draw.line((520, 315, 520, 388), fill=wall, width=7)
    draw.line((522, 200, 790, 200), fill=wall, width=7)
    for x in (145, 325, 595):
        draw.line((x, 50, x + 85, 50), fill="#9bb9be", width=8)
    if finished:
        draw.rounded_rectangle((160, 135, 420, 312), 12, fill=rug)
        draw.rounded_rectangle((125, 92, 345, 160), 12, fill=sofa, outline=wall, width=3)
        draw.ellipse((230, 202, 321, 268), fill="#ede5d4", outline=wall, width=3)
        draw.rounded_rectangle((580, 78, 745, 172), 8, fill=sofa, outline=wall, width=3)
        for x in (570, 631, 692):
            draw.rectangle((x, 322, x + 59, 377), fill="#c6b299", outline=wall, width=2)
    if variant % 2:
        canvas = canvas.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    output = BytesIO()
    canvas.save(output, "PNG")
    return ContentFile(output.getvalue(), name="plan.png")


class Command(BaseCommand):
    help = "Подготовить локальную учебную базу; существующие записи сохраняются."

    @transaction.atomic
    def handle(self, *args, **options):
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "", "admin")
        client, created = User.objects.get_or_create(username="demo-client")
        if created:
            client.set_unusable_password()
            client.save()
        cats = [Category.objects.get_or_create(name=n)[0] for n in ("Планировка", "Эскиз", "2D-дизайн", "3D-дизайн")]
        for i, (name, status) in enumerate([
            ("Гостиная с зоной чтения", Brief.Status.DONE),
            ("Квартира с кухней-столовой", Brief.Status.DONE),
            ("Планировка мастерской", Brief.Status.ACTIVE),
            ("Комната для двух поколений", Brief.Status.NEW),
        ]):
            if Brief.objects.filter(owner=client, title=name).exists():
                continue
            item = Brief(owner=client, title=name, category=cats[i], description="Нужен план расстановки мебели и свободный проход между зонами.", status=status)
            item.room = plan(i, False)
            if status == Brief.Status.DONE:
                item.design = plan(i, True)
            if status == Brief.Status.ACTIVE:
                item.comment = "План получен. Уточняем размеры рабочих зон."
            item.save()
        self.stdout.write("Учебные категории, заявки и администратор готовы.")

