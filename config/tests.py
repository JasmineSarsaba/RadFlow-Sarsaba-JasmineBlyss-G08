from django.test import TestCase, override_settings, RequestFactory

from config.views import custom_500


class CustomErrorPageTests(TestCase):

    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_custom_404_page(self):
        response = self.client.get("/this-page-does-not-exist/")

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")

    def test_custom_500_page(self):
        request = RequestFactory().get("/")

        response = custom_500(request)

        self.assertEqual(response.status_code, 500)
        self.assertContains(
            response,
            "Something Went Wrong",
            status_code=500
        )