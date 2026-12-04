from io import BytesIO
from tempfile import TemporaryDirectory
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from .forms import Register
from .models import Brief, Category


def image(name="room.png", fmt="PNG", extra=0):
    out = BytesIO()
    Image.new("RGB", (10, 10)).save(out, fmt)
    return SimpleUploadedFile(name, out.getvalue() + bytes(extra))


class PortalTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.client_user = User.objects.create_user("reader", password="demo-pass")
        cls.admin = User.objects.create_superuser("admin", "", "admin")
        cls.cat = Category.objects.create(name="Эскиз")

    def setUp(self):
        media = TemporaryDirectory()
        self.addCleanup(media.cleanup)
        self.enterContext(override_settings(MEDIA_ROOT=media.name))
        self.client.force_login(self.client_user)

    def brief(self, **kw):
        return Brief.objects.create(owner=self.client_user, title="Кухня", description="Светлая", category=self.cat, room="rooms/a.png", **kw)

    def test_registration_rules(self):
        data = dict(full_name="Анна Петрова", username="Anna-Test", email="test@example.org", password="secret", repeat="secret", consent=True)
        for key, value in [("full_name","Test"),("username","Анна"),("username","Test1"),("email","ошибка"),("repeat","no"),("consent",False),("username","reader")]:
            with self.subTest(key=key):
                self.assertIn(key, Register({**data, key:value}).errors)
        self.client.logout()
        self.assertRedirects(self.client.post(reverse("register"), data), reverse("cabinet"))
        self.assertTrue(User.objects.get(username="Anna-Test").profile.consent)

    def test_login_and_permissions(self):
        self.assertEqual(self.client.get("/superadmin").status_code,403)
        self.client.logout()
        self.assertEqual(self.client.get("/cabinet/").status_code,302)
        self.assertContains(self.client.post("/login/", {"username":"reader","password":"bad"}), "errorlist")
        self.assertRedirects(self.client.post("/login/", {"username":"reader","password":"demo-pass"}),"/cabinet/")

    def test_valid_images(self):
        for suffix, fmt in [("jpg","JPEG"),("jpeg","JPEG"),("png","PNG"),("bmp","BMP")]:
            response = self.client.post(reverse("create"), {"title":"План","description":"Две комнаты","category":self.cat.pk,"room":image("plan."+suffix,fmt)})
            self.assertRedirects(response, "/cabinet/")
        self.assertEqual(Brief.objects.filter(status="new",owner=self.client_user).count(),4)

    def test_invalid_images_do_not_create_rows(self):
        for file in [image("plan.jpg"),image("plan.gif","GIF"),image(extra=2*1024*1024),SimpleUploadedFile("bad.png",b"bad")]:
            response = self.client.post(reverse("create"), {"title":"План","description":"Эскиз","category":self.cat.pk,"room":file})
            self.assertIn("room",response.context["form"].errors)
        self.assertFalse(Brief.objects.exists())

    def test_private_lists_filter_and_delete(self):
        new = self.brief()
        active = self.brief(status="active")
        other = self.brief()
        other.owner=self.admin
        other.save()
        self.assertEqual(list(self.client.get("/cabinet/?status=new").context["items"]),[new])
        self.assertEqual(self.client.post(reverse("remove",args=[other.pk])).status_code,404)
        self.assertEqual(self.client.post(reverse("remove",args=[active.pk])).status_code,404)
        url=reverse("remove",args=[new.pk])
        self.assertContains(self.client.get(url),"Подтвердите удаление")
        self.client.post(url)
        self.assertFalse(Brief.objects.filter(pk=new.pk).exists())

    def test_decisions_are_final(self):
        self.client.force_login(self.admin)
        for status, required, value in [("active","comment","Принято"),("done","design",image())]:
            item=self.brief()
            url=reverse("decide",args=[item.pk])
            self.assertIn(required,self.client.post(url,{"status":status}).context["form"].errors)
            self.assertRedirects(self.client.post(url,{"status":status,required:value}),"/superadmin")
            self.assertEqual(self.client.post(url,{"status":"active","comment":"Ещё раз"}).status_code,404)
            item.refresh_from_db()
            self.assertEqual(item.status,status)

    def test_gallery_and_counter(self):
        completed=[self.brief(status="done",design="designs/a.png") for _ in range(5)]
        self.brief(status="active")
        self.client.logout()
        page=self.client.get("/")
        self.assertEqual(list(page.context["projects"]),list(reversed(completed))[:4])
        self.assertEqual(page.context["active"],1)

    def test_category_cascade(self):
        item=self.brief()
        url=reverse("delete_category",args=[self.cat.pk])
        self.assertEqual(self.client.post(url).status_code,403)
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(url),"Подтвердите удаление")
        self.client.post(url)
        self.assertFalse(Brief.objects.filter(pk=item.pk).exists())
        self.assertRedirects(self.client.post(reverse("categories"),{"name":"Новая категория"}),reverse("categories"))


    def test_room_plan_is_private(self):
        item = self.brief()
        item.room = image()
        item.save()
        url = item.room.url
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        response.close()
        item.owner = self.admin
        item.save()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
