import os
import pandas as pd
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from latestjob.models import Category, Job, LatestJob, AdmitCard, Result, AnswerKey, Admission, SyllabusCertificate, Syllabus, Certificate, LatestAdmission, ExamCalendar, Important


class Command(BaseCommand):
    help = "Import jobs data from Excel file"

    def add_arguments(self, parser):
        parser.add_argument('excel_file', type=str)

    def handle(self, *args, **kwargs):

        excel_file_path = kwargs['excel_file']

        if not os.path.exists(excel_file_path):
            self.stdout.write(self.style.ERROR("Excel file not found"))
            return

        category, created = Category.objects.get_or_create(
            name="2026",
            defaults={'slug': '2026'}
        )

        df = pd.read_excel(excel_file_path, engine='openpyxl')
        df = df.fillna('')
        records = df.to_dict(orient='records')

        for row in reversed(records):
            main_title = str(row.get('main_Title', '')).strip()

            # 👉 STRICT RULE: Agar main_title nahi hai, toh aage mat badho
            if not main_title:
                print("Skipped: Job without title found")
                continue

            slug = slugify(main_title)

            section = str(row.get('Section', '')).strip()

            # Decide which main model to use based on the section
            if section == "Admission":
                MainModel = Admission
            elif section == "Documents" or section == "Syllabus" or section == "Certificate":
                MainModel = SyllabusCertificate
            else:
                MainModel = Job

            detail_obj, created = MainModel.objects.update_or_create(
                slug=slug,
                defaults={
                    'category': category,
                    'title': main_title,
                    'name_of_post': row.get('Job Title'),
                    'post_date': row.get('Published Date'),
                    'short_information': row.get('Intro'),
                    'advertisement_name': row.get('Exam Title'),
                    'important_dates': row.get('Important Dates'),
                    'application_fee': row.get('Fee'),
                    'total_vacancy': row.get('Total Posts'),
                    'age_limit': row.get('Age'),
                    'eligibility': row.get('eligibility_criteria'),
                    'vacancy_details': (
                        str(row.get('Post_Wise_eligibility_criteria', '')) + "\n\n" +
                        str(row.get('Table1', '')) + "\n" +
                        str(row.get('Table2', '')) + "\n" +
                        str(row.get('Table3', '')) + "\n" +
                        str(row.get('Table4', '')) + "\n" +
                        str(row.get('Table5', '')) + "\n" +
                        str(row.get('Table6', '')) + "\n" +
                        str(row.get('Table7', '')) + "\n" +
                        str(row.get('Table8', '')) + "\n" +
                        str(row.get('Table9', '')) + "\n" +
                        str(row.get('Table10', ''))
                    ),
                    'mode_of_selection': row.get('Mode Of Selection Table'),
                    'apply_link': row.get('Important Links Table'),
                }
            )

            # Now section wise entry create karo
            link_title = str(row.get('Link Title', '')).strip()
            post_date_link = str(row.get('Published Date', '')).strip()

            if MainModel == Job:
                if section == "Latest Jobs":
                    LatestJob.objects.update_or_create(
                        job=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Admit Cards":
                    AdmitCard.objects.update_or_create(
                        job=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Results":
                    Result.objects.update_or_create(
                        job=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Answer Key":
                    AnswerKey.objects.update_or_create(
                        job=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                else:
                    print(f"Bhai ye wala section match nahi hua: '{section}'")
                    
            elif MainModel == Admission:
                if section == "Admission" or section == "Latest Admissions":
                    LatestAdmission.objects.update_or_create(
                        admission=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Admit Cards":
                    AdmitCard.objects.update_or_create(
                        admission=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Results":
                    Result.objects.update_or_create(
                        admission=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Answer Key":
                    AnswerKey.objects.update_or_create(
                        admission=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                else:
                    print(f"Admission wala section match nahi hua: '{section}'")
            
            elif MainModel == SyllabusCertificate:
                if section == "Syllabus" or "syllabus" in str(link_title).lower():
                    Syllabus.objects.update_or_create(
                        syllabus_certificate=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                
                elif section == "Exam Calendar" or "calendar" in str(link_title).lower() or "calender" in str(link_title).lower():
                    ExamCalendar.objects.update_or_create(
                        syllabus_certificate=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Certificate" or "certificate" in str(link_title).lower() or section == "Documents":
                    Certificate.objects.update_or_create(
                        syllabus_certificate=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )
                elif section == "Important" or "important" in str(link_title).lower():
                    Important.objects.update_or_create(
                        syllabus_certificate=detail_obj,
                        defaults={'title': link_title, 'post_date': post_date_link}
                    )

            # 👉 YE RAHA AAPKA ADD KIYA HUA FEATURE
            self.stdout.write(self.style.SUCCESS(f"Store ho gayi: {main_title}"))

        self.stdout.write(self.style.SUCCESS("\n✅ Excel Imported Successfully"))