import csv
from django.core.management.base import BaseCommand
from latestjob.models import Job, AdmitCard, LatestJob, Category # <-- LatestJob Import kiya
from urllib.parse import urlparse
from django.utils import timezone

class Command(BaseCommand):
    help = 'Import Admit Cards + Auto Add New Jobs to LatestJob Section'

    def handle(self, *args, **kwargs):
        csv_file_path = 'admit_cards.csv'
        print(f"Reading file: {csv_file_path}...")

        REMOVE_WORDS = ["Exam Admit Card", "Exam City Details", "Admit Card", "Exam City", "Exam Date", "Interview Letter"]

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                rows = list(reader)
                rows.reverse()

                new_jobs = 0
                new_cards = 0

                for row in rows:
                    raw_link = row.get('link', '').strip()
                    original_title = row.get('title', '').strip()

                    if not raw_link or not original_title: continue

                    # URL Parsing
                    parsed = urlparse(raw_link)
                    path_parts = parsed.path.strip('/').split('/')
                    if len(path_parts) >= 2:
                        cat_slug = path_parts[0]
                        job_slug = path_parts[1]
                        if not cat_slug: continue
                    else:
                        continue

                    category, _ = Category.objects.get_or_create(slug=cat_slug, defaults={'name': cat_slug})

                    # --- CHECK IF JOB EXISTS ---
                    job = Job.objects.filter(slug=job_slug).first()

                    if job:
                        # Agar Job pehle se hai, to Latest Job me dobara mat dalo
                        pass
                    else:
                        # === NEW JOB CREATION LOGIC ===
                        clean_title = original_title
                        for word in REMOVE_WORDS:
                            clean_title = clean_title.replace(word, "")
                        clean_title = " ".join(clean_title.split())

                        # 1. Create Parent Job
                        job = Job.objects.create(
                            slug=job_slug,
                            category=category,
                            title=clean_title,
                            name_of_post=clean_title,
                            post_date=timezone.now(),
                            apply_link=raw_link,
                            short_information='', important_dates='', application_fee='', vacancy_details='', age_limit='',
                        )

                        # 2. PARALLEL ADD TO LATEST JOB (Aapki Requirement)
                        # Kyunki ye job nayi hai, ise Latest Job section me bhi dikhao
                        LatestJob.objects.create(
                            job=job,
                            title=clean_title, # Clean title use karenge
                            post_date=timezone.now()
                        )
                        print(f" [NEW & LATEST] Job Created: {clean_title}")
                        new_jobs += 1

                    # --- ADMIT CARD ENTRY (Hamesha banegi) ---
                    AdmitCard.objects.get_or_create(
                        job=job,
                        title=original_title,
                        defaults={'post_date': timezone.now()}
                    )
                    new_cards += 1

                print(f"\nDone! New Jobs (Added to Latest): {new_jobs}, Admit Cards: {new_cards}")

        except Exception as e:
            print(f"Error: {e}")