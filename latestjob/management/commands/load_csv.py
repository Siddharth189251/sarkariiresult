import csv
import os
from django.core.management.base import BaseCommand
from latestjob.models import latestjob  # Aapka model


class Command(BaseCommand):
    help = 'Load CSV data into Database (Reversed Order)'

    def handle(self, *args, **kwargs):
        # File ka path wahi rakhein jo aapne set kiya tha
        file_path = r'C:\Users\DELL-PC\PycharmProjects\project1\resultIndia\final_data.csv'

        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f"Error: File nahi mili: {file_path}"))
            return

        self.stdout.write("Purana data clear kar raha hoon...")
        latestjob.objects.all().delete()

        self.stdout.write("Reading CSV...")
        jobs_list = []

        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    jobs_list.append(latestjob(
                        title=row['Title'],
                        link=row['Link'],
                        last_date=row['Last Date']
                    ))

            # 🔥 MAGIC LINE: Data ko palat do (Reverse kar do)
            # Jo uppar tha wo neeche chala jayega, jo neeche tha wo uppar aa jayega
            jobs_list.reverse()

            self.stdout.write("Saving to Database...")
            latestjob.objects.bulk_create(jobs_list, batch_size=5000)

            self.stdout.write(
                self.style.SUCCESS(f"Success! {len(jobs_list)} records REVERSED order mein save ho gaye."))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error aa gaya: {e}"))