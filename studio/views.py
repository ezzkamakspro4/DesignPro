from functools import wraps
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, transaction
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from .forms import Register, BriefForm, Decision, CategoryForm
from .models import Brief, Category


def home(request):
    return render(request, "home.html", {
        "projects": Brief.objects.filter(status=Brief.Status.DONE).select_related("category")[:4],
        "active": Brief.objects.filter(status=Brief.Status.ACTIVE).count(),
    })


def register(request):
    form = Register(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        try:
            user = form.save()
        except IntegrityError:
            form.add_error("username", "Этот логин занят.")
        else:
            login(request, user)
            return redirect("cabinet")
    return render(request, "form.html", {"heading": "Регистрация", "action": "Создать аккаунт", "form": form})


def listing(request, items, team=False):
    selected = request.GET.get("status", "")
    if selected in Brief.Status.values:
        items = items.filter(status=selected)
    return render(request, "listing.html", {"items": items.select_related("category", "owner"),
                  "selected": selected, "statuses": Brief.Status.choices, "team": team})


@login_required
def cabinet(request):
    return listing(request, Brief.objects.filter(owner=request.user))


@login_required
def create(request):
    form = BriefForm(request.POST if request.method == "POST" else None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.owner = request.user
        item.save()
        return redirect("cabinet")
    return render(request, "form.html", {"heading": "Заявка на дизайн", "action": "Отправить заявку", "form": form})


@login_required
def remove(request, pk):
    items = Brief.objects.filter(owner=request.user, status=Brief.Status.NEW)
    item = get_object_or_404(items, pk=pk)
    if request.method == "POST":
        items.filter(pk=pk).delete()
        return redirect("cabinet")
    return render(request, "confirm.html", {"item": item.title, "back": "cabinet"})


def administrator(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


@administrator
def dashboard(request):
    return listing(request, Brief.objects.all(), True)


@administrator
def decide(request, pk):
    item = get_object_or_404(Brief, pk=pk, status=Brief.Status.NEW)
    form = Decision(request.POST if request.method == "POST" else None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        with transaction.atomic():
            if not Brief.objects.filter(pk=pk, status=Brief.Status.NEW).update(status=data["status"]):
                return HttpResponse("Заявка уже обработана.", status=409)
            if data["status"] == Brief.Status.DONE:
                item.design = data["design"]
                item.save(update_fields=["design"])
            else:
                item.comment = data["comment"]
                item.save(update_fields=["comment"])
        return redirect("dashboard")
    return render(request, "form.html", {"heading": "Решение по заявке", "item": item, "form": form, "action": "Сохранить решение"})


@administrator
def categories(request):
    form = CategoryForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("categories")
    return render(request, "categories.html", {"categories": Category.objects.order_by("name"), "form": form})


@administrator
def delete_category(request, pk):
    cat = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        cat.delete()
        return redirect("categories")
    return render(request, "confirm.html", {"item": cat.name, "category": True, "count": cat.brief_set.count(), "back": "categories"})


@login_required
def room_file(request, name):
    items = Brief.objects.all() if request.user.is_superuser else Brief.objects.filter(owner=request.user)
    item = get_object_or_404(items, room="rooms/" + name)
    return FileResponse(item.room.open("rb"), filename=name)


def design_file(request, name):
    item = get_object_or_404(Brief, status=Brief.Status.DONE, design="designs/" + name)
    return FileResponse(item.design.open("rb"), filename=name)
