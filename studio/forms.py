from pathlib import Path
from django import forms
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Brief, Category, Profile


class Register(forms.Form):
    full_name = forms.RegexField(r"^[А-Яа-яЁё]+(?:[ -][А-Яа-яЁё]+)*\Z", label="ФИО", max_length=180,
                                 error_messages={"invalid": "Используйте кириллицу, пробелы и дефисы."})
    username = forms.RegexField(r"^[A-Za-z-]+\Z", label="Логин", max_length=150,
                                error_messages={"invalid": "Допустимы латинские буквы и дефис."})
    email = forms.EmailField(label="Email")
    password = forms.CharField(label="Пароль", strip=False, widget=forms.PasswordInput)
    repeat = forms.CharField(label="Повторите пароль", strip=False, widget=forms.PasswordInput)
    consent = forms.BooleanField(label="Согласен на обработку персональных данных")

    def clean_username(self):
        value = self.cleaned_data["username"]
        if User.objects.filter(username__iexact=value).exists():
            raise ValidationError("Этот логин занят.")
        return value

    def clean(self):
        data = super().clean()
        if data.get("repeat") and data.get("password") != data["repeat"]:
            self.add_error("repeat", "Пароли должны совпадать.")
        return data

    @transaction.atomic
    def save(self):
        d = self.cleaned_data
        user = User.objects.create_user(d["username"], d["email"], d["password"])
        Profile.objects.create(user=user, full_name=d["full_name"], consent=d["consent"])
        return user


def check_picture(file):
    if file.size > 2 * 1024 * 1024:
        raise ValidationError("Размер файла превышает 2 МБ.")
    formats = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".bmp": "BMP"}
    suffix = Path(file.name).suffix.lower()
    if suffix not in formats or file.image.format != formats[suffix]:
        raise ValidationError("Нужен файл JPG, JPEG, PNG или BMP соответствующего формата.")


class BriefForm(forms.ModelForm):
    room = forms.ImageField(label="Фото или план помещения", validators=[check_picture],
                            help_text="JPG, JPEG, PNG или BMP, до 2 МБ.")

    class Meta:
        model = Brief
        fields = ["title", "description", "category", "room"]


class Decision(forms.Form):
    status = forms.ChoiceField(label="Новый статус", choices=[(Brief.Status.ACTIVE, "Принято в работу"), (Brief.Status.DONE, "Выполнено")])
    comment = forms.CharField(label="Комментарий для принятия в работу", required=False, widget=forms.Textarea)
    design = forms.ImageField(label="Изображение готового дизайна", required=False, validators=[check_picture])

    def clean(self):
        d = super().clean()
        if d.get("status") == Brief.Status.ACTIVE and not d.get("comment"):
            self.add_error("comment", "Укажите комментарий.")
        if d.get("status") == Brief.Status.DONE and not d.get("design"):
            self.add_error("design", "Прикрепите готовый дизайн.")
        return d


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]

