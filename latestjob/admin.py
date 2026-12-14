from django.contrib import admin
from .models import Category, Job, LatestJob, AdmitCard, Result, AnswerKey, Admission, SyllabusCertificate, Syllabus, Certificate, LatestAdmission, ExamCalendar, Important

# 1. Category Admin
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ['name']
    prepopulated_fields = {'slug': ('name',)}

# 2. PARENT JOB ADMIN (Sabse Important)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'post_date')
    # Ye line sabse jaruri hai. Iske bina search box kaam nahi karega.
    search_fields = ['title', 'slug']
    list_filter = ('category',)
    prepopulated_fields = {'slug': ('title',)}


# 3. LATEST JOB ADMIN (Search Box wala)
class LatestJobAdmin(admin.ModelAdmin):
    autocomplete_fields = ['job']
    list_display = ('title', 'job', 'post_date')
    # Magic Yahan hai:
    # 'title' = Is list ka naam
    # 'job__title' = Parent Job ka naam
    # 'job__slug' = Parent Job ka URL part
    search_fields = ['title', 'job__title', 'job__slug']

# 4. ADMIT CARD ADMIN
class AdmitCardAdmin(admin.ModelAdmin):
    autocomplete_fields = ['job', 'admission']
    list_display = ('title', 'job', 'admission', 'post_date')
    search_fields = ['title', 'job__title', 'job__slug', 'admission__title', 'admission__slug']

# 5. RESULT ADMIN
class ResultAdmin(admin.ModelAdmin):
    autocomplete_fields = ['job', 'admission']
    list_display = ('title', 'job', 'admission', 'post_date')
    search_fields = ['title', 'job__title', 'job__slug', 'admission__title', 'admission__slug']

# 6. ANSWER KEY ADMIN
class AnswerKeyAdmin(admin.ModelAdmin):
    autocomplete_fields = ['job', 'admission']
    list_display = ('title', 'job', 'admission', 'post_date')
    search_fields = ['title', 'job__title', 'job__slug', 'admission__title', 'admission__slug']

# REGISTER MODELS
admin.site.register(Category, CategoryAdmin)
admin.site.register(Job, JobAdmin)
admin.site.register(LatestJob, LatestJobAdmin)
admin.site.register(AdmitCard, AdmitCardAdmin)
admin.site.register(Result, ResultAdmin)
admin.site.register(AnswerKey, AnswerKeyAdmin)

class AdmissionAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'post_date')
    search_fields = ['title', 'slug']
    list_filter = ('category',)
    prepopulated_fields = {'slug': ('title',)}

class SyllabusCertificateAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'post_date')
    search_fields = ['title', 'slug']
    list_filter = ('category',)
    prepopulated_fields = {'slug': ('title',)}

admin.site.register(Admission, AdmissionAdmin)
admin.site.register(SyllabusCertificate, SyllabusCertificateAdmin)

class SyllabusAdmin(admin.ModelAdmin):
    autocomplete_fields = ['syllabus_certificate']
    list_display = ('title', 'syllabus_certificate', 'post_date')
    search_fields = ['title', 'syllabus_certificate__title', 'syllabus_certificate__slug']

class CertificateAdmin(admin.ModelAdmin):
    autocomplete_fields = ['syllabus_certificate']
    list_display = ('title', 'syllabus_certificate', 'post_date')
    search_fields = ['title', 'syllabus_certificate__title', 'syllabus_certificate__slug']

class LatestAdmissionAdmin(admin.ModelAdmin):
    autocomplete_fields = ['admission']
    list_display = ('title', 'admission', 'post_date')
    search_fields = ['title', 'admission__title', 'admission__slug']

class ExamCalendarAdmin(admin.ModelAdmin):
    autocomplete_fields = ['syllabus_certificate']
    list_display = ('title', 'syllabus_certificate', 'post_date')
    search_fields = ['title', 'syllabus_certificate__title', 'syllabus_certificate__slug']

class ImportantAdmin(admin.ModelAdmin):
    autocomplete_fields = ['syllabus_certificate']
    list_display = ('title', 'syllabus_certificate', 'post_date')
    search_fields = ['title', 'syllabus_certificate__title', 'syllabus_certificate__slug']

admin.site.register(Syllabus, SyllabusAdmin)
admin.site.register(Certificate, CertificateAdmin)
admin.site.register(LatestAdmission, LatestAdmissionAdmin)
admin.site.register(ExamCalendar, ExamCalendarAdmin)
admin.site.register(Important, ImportantAdmin)
