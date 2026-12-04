import uuid
from pathlib import Path
from django.conf import settings
from django.db import models


def stored_name(folder, filename):
    return f"{folder}/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


def room_path(instance, filename):
    return stored_name("rooms", filename)


def design_path(instance, filename):
    return stored_name("designs", filename)


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=180)
    consent = models.BooleanField()


class Category(models.Model):
    name = models.CharField("Категория", max_length=80, unique=True)

    def __str__(self):
        return self.name


class Brief(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "Новая"
        ACTIVE = "active", "Принято в работу"
        DONE = "done", "Выполнено"

    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField("Название", max_length=180)
    description = models.TextField("Описание")
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория")
    room = models.ImageField("Фото или план помещения", upload_to=room_path)
    created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=8, choices=Status, default=Status.NEW)
    comment = models.TextField(blank=True)
    design = models.ImageField(upload_to=design_path, blank=True)

    class Meta:
        ordering = ["-created", "-pk"]

