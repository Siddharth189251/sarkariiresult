import csv
from django.core.management.base import BaseCommand
from latestjob.models import Job, LatestJob, Category, AdmitCard, Result, AnswerKey
from urllib.parse import urlparse
from django.utils import timezone
from django.db import connection  # ID Reset karne ke liye


class Command(BaseCommand):
    help = 'Auto-Clean Old Data & Feed New Data (Reverse Order)'

    def handle(self, *args, **kwargs):
        csv_file_path = 'final_data.csv'
        print("------------------------------------------------")
        print("STEP 1: Purana Data Delete kar raha hu...")

        # 1. DELETE ALL DATA
        # Pehle child tables delete karenge, fir parent
        LatestJob.objects.all().delete()
        AdmitCard.objects.all().delete()
        Result.objects.all().delete()
        AnswerKey.objects.all().delete()
        Job.objects.all().delete()
        Category.objects.all().delete()

        print(" -> Data Deleted Successfully.")

        # 2. RESET IDs to 1 (SQLite Specific)
        # Ye step zaroori hai taaki ID 100, 101 se nahi balki 1, 2 se shuru ho
        print("STEP 2: IDs Reset kar raha hu...")
        with connection.cursor() as cursor:
            # SQLite me sequence table hoti hai, usko saaf kar denge
            cursor.execute("DELETE FROM sqlite_sequence;")

        print(" -> IDs Reset Done (Ab entry ID 1 se shuru hogi).")

        # 3. FEED NEW DATA
        print(f"STEP 3: '{csv_file_path}' se Naya Data Feed kar raha hu...")

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)

                # REVERSE LIST (Taaki last wala pehle aaye)
                rows = list(reader)
                rows.reverse()

                count_new = 0
                count_linked = 0

                for row in rows:
                    raw_link = row.get('link', '').strip()
                    title_text = row.get('title', '').strip()
                    raw_date_text = row.get('lastdate', '').strip()

                    if not raw_link or not title_text:
                        continue

                    # --- SMART DATE ---
                    final_date_html = ""
                    if raw_date_text:
                        if "last date" in raw_date_text.lower():
                            final_date_html = f"<b>{raw_date_text}</b>"
                        else:
                            final_date_html = f"<b>Last Date : {raw_date_text}</b>"

                    # --- URL PARSING ---
                    parsed = urlparse(raw_link)
                    path_parts = parsed.path.strip('/').split('/')

                    if len(path_parts) >= 2:
                        cat_slug = path_parts[0]
                        job_slug = path_parts[1]
                    else:
                        print(f"Skipping Invalid URL: {raw_link}")
                        continue

                    # --- CREATE/GET CATEGORY ---
                    category, _ = Category.objects.get_or_create(
                        slug=cat_slug,
                        defaults={'name': cat_slug}
                    )

                    # --- CREATE/UPDATE PARENT JOB ---
                    # Kyunki humne sab delete kar diya hai, pehli baar me create hoga.
                    # Agar CSV me same slug dobara aaya, to update hoga.
                    job, created = Job.objects.update_or_create(
                        slug=job_slug,
                        defaults={
                            'category': category,
                            'title': title_text,
                            'name_of_post': title_text,
                            'post_date': timezone.now(),
                            'important_dates': final_date_html,
                            'apply_link': raw_link,
                            # Blank fields
                            'short_information': '',
                            'advertisement_name': '',
                            'application_fee': '',
                            'total_vacancy': '',
                            'age_limit': '',
                            'vacancy_details': '',
                            'mode_of_selection': '',
                        }
                    )

                    # --- CREATE LATEST JOB LIST ENTRY ---
                    # Yahan hamesha nayi entry banegi (Duplicate Title Allowed in List)
                    LatestJob.objects.create(
                        job=job,
                        title=title_text,
                        post_date=timezone.now()
                    )

                    if created:
                        count_new += 1
                        print(f" [NEW] {title_text} (ID: {job.id})")
                    else:
                        count_linked += 1
                        print(f" [LINKED] {title_text} (Same URL)")

                print("------------------------------------------------")
                print(f"SUCCESS! Total New Jobs: {count_new}, Extra Links: {count_linked}")
                print("------------------------------------------------")

        except FileNotFoundError:
            print("Error: 'manual_data.csv' file nahi mili!")
        except Exception as e:
            print(f"Error: {e}")