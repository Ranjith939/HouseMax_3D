from django.core.management import call_command
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Load all sample content: catalogue, materials library and concept projects (idempotent)."

    def handle(self, *args, **options):
        from catalog.content import seed_finishes
        from inspiration.content import seed_projects

        call_command("seed_products", stdout=self.stdout)
        self.stdout.write(f"Seeded {seed_finishes()} material finishes.")
        self.stdout.write(f"Seeded {seed_projects()} concept projects.")
