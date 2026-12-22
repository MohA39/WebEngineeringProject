"""Runs the tests with a temporary media folder, so test posters never land in the real media/."""
import tempfile

from django.test.runner import DiscoverRunner
from django.test.utils import override_settings


class TempMediaRunner(DiscoverRunner):
    def run_tests(self, *args, **kwargs):
        with tempfile.TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            return super().run_tests(*args, **kwargs)
