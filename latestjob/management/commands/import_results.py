import csv
from django.core.management.base import BaseCommand
from latestjob.models import Job, Result, LatestJob, Category # <-- LatestJob Import kiya
from urllib.parse import urlparse
from django.utils import timezone

class Command(BaseCommand):
    help = 'Import Results + Auto Add New Jobs to LatestJob Section'

    def handle(self, *args, **kwargs):
        csv_file_path = 'results.csv'
        print(f"Reading file: {csv_file_path}...")

        REMOVE_WORDS = ["Final Result", "Marks", "Result"]

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                rows = list(reader)
                rows.reverse()

                new_jobs = 0
                new_results = 0

                for row in rows:
                    raw_link = row.get('link', '').strip()
                    original_title = row.get('title', '').strip()

                    if not raw_link or not original_title: continue

                    parsed = urlparse(raw_link)
                    path_parts = parsed.path.strip('/').split('/')
                    if len(path_parts) >= 2:
                        cat_slug = path_parts[0]
                        job_slug = path_parts[1]
                        if not cat_slug: continue
                    else:
                        continue

                    category, _ = Category.objects.get_or_create(slug=cat_slug, defaults={'name': cat_slug})

                    # --- CHECK JOB ---
                    job = Job.objects.filter(slug=job_slug).first()

                    if job:
                        # Job exists -> No change in Latest Job
                        pass
                    else:
                        # === NEW JOB CREATION ===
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

                        # 2. PARALLEL ADD TO LATEST JOB
                        LatestJob.objects.create(
                            job=job,
                            title=clean_title,
                            post_date=timezone.now()
                        )
                        print(f" [NEW & LATEST] Job Created: {clean_title}")
                        new_jobs += 1

                    # --- RESULT ENTRY ---
                    Result.objects.get_or_create(
                        job=job,
                        title=original_title,
                        defaults={'post_date': timezone.now()}
                    )
                    new_results += 1

                print(f"\nDone! New Jobs (Added to Latest): {new_jobs}, Results: {new_results}")

        except Exception as e:
            print(f"Error: {e}")