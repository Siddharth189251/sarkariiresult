import csv
import datetime
from django.core.management.base import BaseCommand
from latestjob.models import Job
from django.utils.timezone import make_aware


class Command(BaseCommand):
    help = 'Update Job Details from CSV file'

    def handle(self, *args, **kwargs):
        # CSV File ka naam
        csv_file_path = 'job_data.csv'
        print(f"Reading file: {csv_file_path}...")

        try:
            with open(csv_file_path, newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)

                updated_count = 0
                skipped_count = 0

                for row in reader:
                    # 1. Slug se Job Dhundo
                    slug = row.get('Job_Folder_Name', '').strip()

                    if not slug:
                        continue

                    job = Job.objects.filter(slug=slug).first()

                    if job:
                        # 2. Data Nikalo
                        post_name = row.get('Post_Name', '').strip()
                        post_date_str = row.get('Post_Date', '').strip()
                        short_info = row.get('Short_Info', '').strip()
                        imp_dates = row.get('Important_Dates_HTML', '').strip()
                        app_fee = row.get('Application_Fee_HTML', '').strip()

                        # 3. Date Parse Karo (String -> DateTime)
                        # Format example: "10 January 2019 | 01:16 PM"
                        if post_date_str:
                            try:
                                # String ko datetime object me badalna
                                dt_obj = datetime.datetime.strptime(post_date_str, "%d %B %Y | %I:%M %p")
                                # Timezone aware banana (Django ke liye zaroori hai)
                                job.post_date = make_aware(dt_obj)
                            except ValueError:
                                print(f" [Date Error] Could not parse date for {slug}: {post_date_str}")
                                # Agar date parse na ho, to purani hi rehne do
                                pass

                        # 4. Baaki Details Update Karo
                        if post_name: job.name_of_post = post_name
                        if short_info: job.short_information = short_info
                        if imp_dates: job.important_dates = imp_dates
                        if app_fee: job.application_fee = app_fee

                        # 5. Save Job
                        job.save()
                        print(f" [UPDATED] {slug}")
                        updated_count += 1

                    else:
                        print(f" [NOT FOUND] Job with slug '{slug}' not found.")
                        skipped_count += 1

                print(f"\n---------------------------------------")
                print(f"Task Complete!")
                print(f"Total Jobs Updated: {updated_count}")
                print(f"Jobs Not Found: {skipped_count}")

        except FileNotFoundError:
            print(f"Error: '{csv_file_path}' file nahi mili! File ko project folder me rakhein.")
        except Exception as e:
            print(f"Error: {e}")