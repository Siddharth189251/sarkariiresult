import csv
from datetime import datetime
from django.core.management.base import BaseCommand
from latestjob.models import latestjob as Job, Category  # Apne app ka naam check kr lena
from urllib.parse import urlparse


class Command(BaseCommand):
    help = 'Import jobs in REVERSE order (Bottom to Top)'

    def handle(self, *args, **kwargs):
        csv_file_path = 'final_data.csv'
        csv_file_path = 'final_data.csv'
        print(f"Reading file: {csv_file_path}...")

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)

                # --- MAGIC CHANGE IS HERE ---
                # 1. Pehle sara data list me convert kiya
                all_rows = list(reader)

                # 2. Ab list ko ULTA (Reverse) kar diya
                # Isse last wali line pehle aayegi, aur first wali last me
                all_rows.reverse()

                print(f"Total rows found: {len(all_rows)}. Starting Reverse Import...")

                count_total = 0

                # Ab loop reverse list par chalega
                for row in all_rows:
                    full_url = row.get('link', '').strip()
                    title = row.get('title', '').strip()
                    raw_date_str = row.get('last_date', '').strip()

                    # --- Baaki Logic Same Rahega ---

                    if not full_url: continue

                    # URL Parsing
                    parsed_url = urlparse(full_url)
                    path_parts = parsed_url.path.strip('/').split('/')

                    if len(path_parts) >= 2:
                        cat_slug = path_parts[0]
                        job_slug = path_parts[1]
                    else:
                        print(f"Skipping Invalid Link: {full_url}")
                        continue

                    # Category
                    category, _ = Category.objects.get_or_create(
                        slug=cat_slug,
                        defaults={'name': cat_slug}
                    )

                    # Date Parsing
                    final_last_date = None
                    if raw_date_str:
                        if ":" in raw_date_str:
                            clean_date_str = raw_date_str.split(":")[-1].strip()
                        else:
                            clean_date_str = raw_date_str

                        for fmt in ['%d/%m/%Y', '%d-%m-%Y', '%Y-%m-%d']:
                            try:
                                final_last_date = datetime.strptime(clean_date_str, fmt)
                                break
                            except ValueError:
                                continue

                    # Save Job
                    try:
                        job_data = {
                            'title': title,
                            'category': category,
                        }
                        if final_last_date:
                            job_data['last_date'] = final_last_date

                        obj, created = Job.objects.update_or_create(
                            slug=job_slug,
                            defaults=job_data
                        )

                        action = "Created (ID: {})".format(obj.id) if created else "Updated"
                        print(f"[{action}] {title}")
                        count_total += 1

                    except Exception as e:
                        print(f"ERROR: {e}")

                print(f"\n--- DONE: Processed {count_total} items in Reverse Order ---")

        except FileNotFoundError:
            print("CSV File nahi mili!")