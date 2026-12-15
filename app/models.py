from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.utils import timezone
import uuid

def generate_8_digit_uuid():
    return str(uuid.uuid4().hex)[:8]

def generate_12_digit_uuid():
    return str(uuid.uuid4().hex)[:12]

class UserRoleMaster(models.Model):
    id = models.AutoField(primary_key=True)
    role_name = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        verbose_name = "User Role"
        verbose_name_plural = "User Roles"

class User(AbstractUser):
    email = models.EmailField(unique=True, null=True, blank=True)
    phone = models.CharField(max_length=15, unique=True, null=True, blank=True)
    fullname = models.CharField(max_length=255, null=True, blank=True)
    profile_picture_path = models.CharField(max_length=1255, null=True, blank=True)
    institute_id = models.CharField(max_length=255, null=True, blank=True)
    is_active = models.BooleanField(default=False)
    user_role = models.ForeignKey(UserRoleMaster, on_delete=models.SET_NULL, null=True, blank=True)
    login_attempts_count = models.PositiveIntegerField(null=True, blank=True)
    exam_of_interest = models.CharField(max_length=255, null=True, blank=True)
    date_joined = models.DateTimeField(null=True, blank=True)
    is_student = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)
    is_evaluator = models.BooleanField(default=False)
    is_writer = models.BooleanField(default=False)

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = []

    def __str__(self):
        return self.phone
    

class OtpModel(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    phone = models.CharField(max_length=20, null=True, blank=True)
    otp = models.CharField(max_length=10, null=True, blank=True)
    otp_time = models.DateTimeField(null=True, blank=True)
    otp_count = models.IntegerField(default=0)
    is_phone_otp = models.BooleanField(default=False)
    is_email_otp = models.BooleanField(default=False)

    class Meta:
        db_table = 'otp_model'
        verbose_name = "OTP Model"
        verbose_name_plural = "OTP Models"

class Banner(models.Model):
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    image_path = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'banner'
        verbose_name = "Banner"
        verbose_name_plural = "Banners"

class CourseTypeMaster(models.Model):  # 
    id = models.AutoField(primary_key=True)
    course_name = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = 'course_type_master'
        verbose_name = "Course Type"
        verbose_name_plural = "Course Types"

class ExamTypeMaster(models.Model):  # prelims mains
    id = models.AutoField(primary_key=True)
    exam_type_name = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = 'exam_type_master'
        verbose_name = "Exam Type"
        verbose_name_plural = "Exam Types"

class ExamMaster(models.Model): # upsc exams and state pscs
    id = models.AutoField(primary_key=True)
    exam_name = models.CharField(max_length=100, null=True, blank=True)

    class Meta:
        db_table = 'exam_master'
        verbose_name = "Exam"
        verbose_name_plural = "Exams"

class SubTopicMaster(models.Model): #
    id = models.AutoField(primary_key=True)
    sub_topic_name = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'sub_topic_master'
        verbose_name = "Sub Topic"
        verbose_name_plural = "Sub Topics"

class SubjectMaster(models.Model):
# Polity
# Indian Geography
# World Geography
# Physical Geography
# Human Geography
# Ancient India
# Medieval India
# Modern India
# Art and Culture
# Indian Economy
# Environment
# Science and Tech
# Social Justice
# Indian Society
# International Relation
# internal Security
    id = models.AutoField(primary_key=True)
    exam = models.ForeignKey(ExamMaster, on_delete=models.CASCADE, null=True, blank=True)
    subject_name = models.CharField(max_length=100, null=True, blank=True)
    is_optional = models.BooleanField(default=False)
    sub_topics = models.ManyToManyField(SubTopicMaster, blank=True)

    class Meta:
        db_table = 'subject_master'
        verbose_name = "Subject"
        verbose_name_plural = "Subjects"

class TagsMaster(models.Model):
# Polity
# History
# Geography
# Economics
# S&T
# Environment
# Art & Culture
# IR
# Ethics
# Social Issues
# Social Justice
# Governance
# Disaster Management
# Security Issues
# Current Affairs
    id = models.AutoField(primary_key=True)
    tag_name = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'tags_master'
        verbose_name = "Tag"
        verbose_name_plural = "Tags"



class ContentTypeMaster(models.Model): 
# Misc
# Monthly Magzine
# NCERT
# PractiseIAS Release
# PYQ
# Reading Material
# Weekly Magzine
    id = models.AutoField(primary_key=True)
    content_type = models.CharField(max_length=50, null=True, blank=True)

    class Meta:
        db_table = 'content_type_master'
        verbose_name = "Content Type"
        verbose_name_plural = "Content Types"

class QuestionCategoryMaster(models.Model): 
# PYQ
# Static GS
# Current Affairs
# NCERT
# CSAT-LR
# CSAT-VR
# CSAT-Math
    id = models.AutoField(primary_key=True)
    question_type = models.CharField(max_length=20, null=True, blank=True)

class Question(models.Model):
    id = models.BigAutoField(primary_key=True)
    # qn_id = models.UUIDField(default=uuid.uuid4, editable=False, db_index=True)
    qn_category = models.ForeignKey(QuestionCategoryMaster, on_delete=models.SET_NULL, null=True, blank=True)
    qn_type = models.ForeignKey(ExamTypeMaster, null=True, blank=True, on_delete=models.SET_NULL) #mcq or open response
    related_exam = models.ForeignKey(ExamMaster, null=True, blank=True, on_delete=models.SET_NULL)
    year = models.CharField(max_length=50, null=True, blank=True)
    month = models.CharField(max_length=50, null=True, blank=True)
    question = models.TextField(null=True, blank=True)
    qn_image_path = models.CharField(max_length=255, null=True, blank=True)
    option_a = models.TextField(null=True, blank=True)
    option_b = models.TextField(null=True, blank=True)
    option_c = models.TextField(null=True, blank=True)
    option_d = models.TextField(null=True, blank=True)
    option_e = models.TextField(null=True, blank=True)
    correct_option = models.CharField(max_length=5, null=True, blank=True)
    option_a_image_path = models.CharField(max_length=1255, null=True, blank=True)
    option_b_image_path = models.CharField(max_length=1255, null=True, blank=True)
    option_c_image_path = models.CharField(max_length=1255, null=True, blank=True)
    option_d_image_path = models.CharField(max_length=1255, null=True, blank=True)
    option_e_image_path = models.CharField(max_length=1255, null=True, blank=True)
    related_subject = models.ForeignKey(SubjectMaster, on_delete=models.SET_NULL, null=True, blank=True)
    tags = models.ManyToManyField(TagsMaster, blank=True)
    subtopic = models.ManyToManyField(SubTopicMaster, blank=True)
    explanation = models.TextField(null=True, blank=True)
    is_mcq = models.BooleanField(default=False)

    class Meta:
        db_table = 'question'
        verbose_name = "Question"
        verbose_name_plural = "Questions"

class Set(models.Model):
    id = models.AutoField(primary_key=True)
    # setid = models.UUIDField(default=uuid.uuid4, editable=False, db_index=True)
    set_name = models.CharField(max_length=250, null=True, blank=True)
    exam_type = models.ForeignKey(ExamTypeMaster, on_delete=models.SET_NULL, null=True, blank=True)
    exam = models.ForeignKey(ExamMaster, on_delete=models.SET_NULL, null=True, blank=True)
    subject = models.ForeignKey(SubjectMaster, on_delete=models.SET_NULL, null=True, blank=True)
    tags= models.ForeignKey(TagsMaster, on_delete=models.SET_NULL, null=True, blank=True)
    no_of_questions = models.IntegerField(null=True, blank=True)
    set_questions = models.ManyToManyField(Question, related_name='set_questions')
    set_category = models.CharField(max_length=50, null=True, blank=True)
    isactive = models.BooleanField(default=True)
    is_gs = models.BooleanField(default=False)
    is_csat = models.BooleanField(default=False)
    is_current = models.BooleanField(default=False)
    is_optional = models.BooleanField(default=False)
    marks_per_question = models.FloatField(default=2.0, null=True, blank=True)
    is_negative = models.BooleanField(default=True)
    set_syllabus = models.CharField(max_length=1000, null=True, blank=True)
    is_user_created_set = models.BooleanField(default=False)

    class Meta:
        db_table = 'set'
        verbose_name = "Set"
        verbose_name_plural = "Sets"

class Courses(models.Model):
    id = models.AutoField(primary_key=True)
    # courseid = models.UUIDField(default=uuid.uuid4, editable=False, db_index=True)
    coursetype = models.CharField(max_length=50, null=True, blank=True)
    relatedExam = models.ForeignKey(ExamMaster, on_delete=models.SET_NULL, null=True, blank=True)
    exam_type = models.ForeignKey(ExamTypeMaster, on_delete=models.SET_NULL, null=True, blank=True)
    coursename = models.CharField(max_length=100, null=True, blank=True)
    no_of_sets = models.IntegerField(null=True, blank=True)
    isactive = models.BooleanField(default=True)
    added_date = models.DateTimeField(null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    is_static = models.BooleanField(default=False)
    is_pre_course = models.BooleanField(default=False)
    is_mains_course = models.BooleanField(default=False)
    is_integrated_course = models.BooleanField(default=False)
    course_broucher_path = models.CharField(max_length=1255, null=True, blank=True)
    course_price = models.CharField(max_length=10, null=True, blank=True)
    no_of_interests = models.IntegerField(default=1, null=True, blank=True)
    no_of_enrollments = models.IntegerField(default=1, null=True, blank=True)
    course_sets = models.ManyToManyField(Set, related_name='course_sets')

    class Meta:
        db_table = 'courses'
        verbose_name = "Course"
        verbose_name_plural = "Courses"



class UserInterest(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    course_of_interest = models.ManyToManyField(Courses, related_name='course_interest')
    liked_courses = models.ManyToManyField(Courses, related_name='liked_courses')
    exam_of_interest = models.ManyToManyField(ExamMaster, related_name='exam_of_interest')
    keyword_searched = models.JSONField(default=dict, null=True, blank=True)
    timestamp = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'user_interest'
        verbose_name = "User Interest"
        verbose_name_plural = "User Interests"

class UserCreatedSet(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    set = models.ForeignKey(Set, on_delete=models.CASCADE, null=True, blank=True)
    timestamp = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'user_created_set'
        verbose_name = "User Created Set"
        verbose_name_plural = "User Created Sets"

class CourseEnrollment(models.Model):
    id = models.BigAutoField(primary_key=True)
    enrollment_id = models.CharField(max_length=50, null=True, blank=True, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    course = models.ForeignKey(Courses, on_delete=models.CASCADE, null=True, blank=True)
    sets = models.ManyToManyField(Set, related_name='enrollments', blank=True)
    enrolled_date = models.DateTimeField(null=True, blank=True)
    course_duration = models.DateTimeField(null=True, blank=True)
    isActive = models.BooleanField(default=True)
    progress = models.DecimalField(max_digits=5, decimal_places=2, default=0.00, null=True, blank=True)

    class Meta:
        db_table = 'course_enrollment'
        verbose_name = "Course Enrollment"
        verbose_name_plural = "Course Enrollments"

class Blog(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.CharField(max_length=100)
    tags = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    imagepath = models.CharField(max_length=250, null=True, blank=True)

    class Meta:
        db_table = 'blog'
        verbose_name = "Blog"
        verbose_name_plural = "Blogs"

class AnswerSubmission(models.Model):
    id = models.BigAutoField(primary_key=True)
    submitted_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    submission_time = models.DateTimeField(null=True, blank=True)
    exam = models.ForeignKey(ExamMaster, on_delete=models.CASCADE, null=True, blank=True)
    subject = models.ForeignKey(SubjectMaster, on_delete=models.CASCADE, null=True, blank=True)
    is_gs = models.BooleanField(default=True)
    is_essay = models.BooleanField(default=False)
    is_optional = models.BooleanField(default=False)
    submission_file_path = models.CharField(max_length=1550, null=True, blank=True)
    answer_count = models.IntegerField(default=1, null=True, blank=True)
    evaluation_status = models.BooleanField(default=False)

    class Meta:
        db_table = 'answer_submission'
        verbose_name = "Answer Submission"
        verbose_name_plural = "Answer Submissions"

class Evaluation(models.Model):
    id = models.AutoField(primary_key=True)
    answer_sheet = models.ForeignKey(AnswerSubmission, on_delete=models.CASCADE, null=True, blank=True)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_date = models.DateTimeField(null=True, blank=True)
    evaluated_date = models.DateTimeField(null=True, blank=True)
    evaluated_file_path = models.CharField(max_length=1550, null=True, blank=True)
    evaluation_remark = models.TextField(null=True, blank=True)
    evaluation_status = models.BooleanField(default=False)
    students_remark = models.TextField(null=True, blank=True)
    marks_given = models.FloatField(default=1.0, null=True, blank=True)
    out_of_total = models.FloatField(default=1.0, null=True, blank=True)

    class Meta:
        db_table = 'evaluation'
        verbose_name = "Evaluation"
        verbose_name_plural = "Evaluations"

class EvaluationFeedback(models.Model):
    id = models.BigAutoField(primary_key=True)
    evaluation_id = models.ForeignKey(Evaluation, on_delete=models.CASCADE, null=True, blank=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    feedback_message = models.TextField(null=True, blank=True)
    feedback_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'feedback'
        verbose_name = "Feedback"
        verbose_name_plural = "Feedbacks"

class StudentPerformance(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='student_performance', null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    gs1_count = models.CharField(max_length=5, null=True, blank=True)
    gs2_count = models.CharField(max_length=5, null=True, blank=True)
    gs3_count = models.CharField(max_length=5, null=True, blank=True)
    gs4_count = models.CharField(max_length=5, null=True, blank=True)
    optional1_count = models.CharField(max_length=5, null=True, blank=True)
    optional2_count = models.CharField(max_length=5, null=True, blank=True)
    essay_count = models.CharField(max_length=5, null=True, blank=True)

    class Meta:
        db_table = 'student_performance'
        verbose_name = "Student Performance"
        verbose_name_plural = "Student Performances"

class StudentMcqPerformance(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='student_mcq_performance', null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    
    # History
    ancient_history_attempt = models.IntegerField(default=0)
    ancient_history_correct = models.IntegerField(default=0)
    medieval_history_attempt = models.IntegerField(default=0)
    medieval_history_correct = models.IntegerField(default=0)
    modern_history_attempt = models.IntegerField(default=0)
    modern_history_correct = models.IntegerField(default=0)
    art_culture_attempt = models.IntegerField(default=0)
    art_culture_correct = models.IntegerField(default=0)
    
    # Geography
    physical_geography_attempt = models.IntegerField(default=0)
    physical_geography_correct = models.IntegerField(default=0)
    indian_geography_attempt = models.IntegerField(default=0)
    indian_geography_correct = models.IntegerField(default=0)
    world_geography_attempt = models.IntegerField(default=0)
    world_geography_correct = models.IntegerField(default=0)
    
    # Polity
    indian_polity_attempt = models.IntegerField(default=0)
    indian_polity_correct = models.IntegerField(default=0)
    
    # Economy
    indian_economy_attempt = models.IntegerField(default=0)
    indian_economy_correct = models.IntegerField(default=0)
    
    # Environment
    environment_attempt = models.IntegerField(default=0)
    environment_correct = models.IntegerField(default=0)
    
    # Science & Tech
    science_tech_attempt = models.IntegerField(default=0)
    science_tech_correct = models.IntegerField(default=0)
    
    # Current Affairs
    current_affairs_attempt = models.IntegerField(default=0)
    current_affairs_correct = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'student_mcq_performance'
        verbose_name = "Student Prelims Test Performance"
        verbose_name_plural = "Student Prelims Test Performances"

class UserCalendarEvent(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='calendar_events')
    title = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()

    class Meta:
        db_table = 'student_calendar_event'
        verbose_name = "Student Calendar Event"
        verbose_name_plural = "Student Calendar Events"


class EvaluatorPerformance(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='evaluator_performance', null=True, blank=True)
    gs_assigned = models.CharField(max_length=5, null=True, blank=True)
    gs_evaluated = models.CharField(max_length=5, null=True, blank=True)
    optional_assigned = models.CharField(max_length=5, null=True, blank=True)
    optional_evaluated = models.CharField(max_length=5, null=True, blank=True)
    essay_assigned = models.CharField(max_length=5, null=True, blank=True)
    essay_evaluated = models.CharField(max_length=5, null=True, blank=True)
    total_earnings = models.CharField(max_length=5, null=True, blank=True)
    balance_amount = models.CharField(max_length=5, null=True, blank=True)

    class Meta:
        db_table = 'evaluator_performance'
        verbose_name = "Evaluator Performance"
        verbose_name_plural = "Evaluator Performances"

class SetAttempt(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    related_course = models.ForeignKey(Courses, on_delete=models.CASCADE, null=True, blank=True)
    related_set = models.ForeignKey(Set, on_delete=models.CASCADE, null=True, blank=True)
    attempt_date = models.DateTimeField(null=True, blank=True)
    attempt_count = models.IntegerField(default=0, null=True, blank=True)
    user_answer_response = models.JSONField(default=dict, null=True, blank=True)  # Field to store user responses
    doubtful_responses = models.JSONField(default=dict, null=True, blank=True)

    class Meta:
        db_table = 'set_attempt'
        verbose_name = "Set Attempt"
        verbose_name_plural = "Set Attempts"

class DailyContentModel(models.Model):
    id = models.BigAutoField(primary_key=True)
    news_content = models.TextField(null=True, blank=True)
    related_questions = models.ManyToManyField(Question, related_name='dca_questions', blank=True)
    upload_time = models.DateTimeField(null=True, blank=True)
    upload_by = models.ForeignKey(User, related_name='dca_uploader', null=True, blank=True, on_delete=models.SET_NULL)
    tags = models.ManyToManyField(TagsMaster, related_name='tags', blank=True)

    class Meta:
        db_table = 'daily_content_model'
        verbose_name = "Daily Content"
        verbose_name_plural = "Daily Contents"

class ContentModel(models.Model):
    id = models.BigAutoField(primary_key=True)
    content_name = models.CharField(max_length=255, null=True, blank=True)
    related_standard = models.CharField(max_length=50, null=True, blank=True)
    content_year = models.CharField(max_length=5, null=True, blank=True)
    content_type = models.ForeignKey(ContentTypeMaster, related_name='content',null=True, blank=True, on_delete=models.SET_NULL)
    related_exam = models.ForeignKey(ExamMaster, on_delete=models.SET_NULL, null=True, blank=True)
    exam_type = models.ForeignKey(ExamTypeMaster, on_delete=models.SET_NULL, null=True, blank=True)
    file_path = models.CharField(max_length=250, null=True, blank=True)
    upload_time = models.DateTimeField(null=True, blank=True)
    upload_by = models.ForeignKey(User, related_name='uplpoad_by', on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        db_table = 'content_model'
        verbose_name = "Content"
        verbose_name_plural = "Contents"

class UserNotification(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE)
    notification_message = models.CharField(max_length=500, null=True, blank=True)
    notification_time = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    type = models.CharField(max_length=50, null=True, blank=True)
    is_seen = models.BooleanField(default=False)
    course = models.ForeignKey(Courses, null=True, blank=True, on_delete=models.CASCADE)
    set = models.ForeignKey(Set, null=True, blank=True, on_delete=models.CASCADE)
    answer_submission = models.ForeignKey(AnswerSubmission, null=True, blank=True, on_delete=models.CASCADE)
    evaluation = models.ForeignKey(Evaluation, null=True, blank=True, on_delete=models.CASCADE)

    class Meta:
        db_table = 'user_notification'
        verbose_name = "UserNotification"
        verbose_name_plural = "UserNotifications"

class Event(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField()
    start_time = models.DateTimeField()
    end_time = models.DateTimeField()
    location = models.CharField(max_length=255, blank=True)
    organizer = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title
    
class UserFeedback(models.Model):
    id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    feedback_message = models.TextField(null=True, blank=True)
    feedback_time = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'user_feedback'
        verbose_name = "User Feedback"
        verbose_name_plural = "User Feedbacks"

# for institute registration and login

# class Institute(models.Model):
#     id = models.AutoField(primary_key=True)
#     name = models.CharField(max_length=255)
#     email = models.EmailField(unique=True)
#     address = models.TextField()
#     institute_type = models.CharField(max_length=50)  # school, coaching, etc.
#     unique_id = models.CharField(max_length=50, unique=True)
#     registered_date = models.DateTimeField(auto_now_add=True)

#     class Meta:
#         db_table = 'institute'
#         verbose_name = "Institute"
#         verbose_name_plural = "Institutes"

#     def __str__(self):
#         return self.name

# class Teacher(models.Model):
#     id = models.AutoField(primary_key=True)
#     user = models.OneToOneField(User, on_delete=models.CASCADE)
#     institute = models.ForeignKey(Institute, on_delete=models.CASCADE)
#     name = models.CharField(max_length=255)
#     phone = models.CharField(max_length=15, unique=True)

#     class Meta:
#         db_table = 'teacher'
#         verbose_name = "Teacher"
#         verbose_name_plural = "Teachers"

#     def __str__(self):
#         return self.name

# class Class(models.Model):
#     id = models.AutoField(primary_key=True)
#     institute = models.ForeignKey(Institute, on_delete=models.CASCADE)
#     class_name = models.CharField(max_length=50)

#     class Meta:
#         db_table = 'class'
#         verbose_name = "Class"
#         verbose_name_plural = "Classes"

#     def __str__(self):
#         return self.class_name

# class Section(models.Model):
#     id = models.AutoField(primary_key=True)
#     class_name = models.ForeignKey(Class, on_delete=models.CASCADE)
#     section_name = models.CharField(max_length=50)
#     section_strength = models.IntegerField(default=0)

#     class Meta:
#         db_table = 'section'
#         verbose_name = "Section"
#         verbose_name_plural = "Sections"

#     def __str__(self):
#         return self.section_name

# class Student(models.Model):
#     id = models.AutoField(primary_key=True)
#     name = models.CharField(max_length=255)
#     institute = models.ForeignKey(Institute, on_delete=models.CASCADE)
#     class_name = models.ForeignKey(Class, on_delete=models.CASCADE)
#     section = models.ForeignKey(Section, on_delete=models.CASCADE)
#     roll_number = models.CharField(max_length=50)
#     phone = models.CharField(max_length=15, null=True, blank=True)

#     class Meta:
#         db_table = 'student'
#         verbose_name = "Student"
#         verbose_name_plural = "Students"

#     def __str__(self):
#         return self.name

# class Test(models.Model):
#     id = models.AutoField(primary_key=True)
#     teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE)
#     class_name = models.ForeignKey(Class, on_delete=models.CASCADE)
#     section = models.ForeignKey(Section, on_delete=models.CASCADE)
#     test_name = models.CharField(max_length=255)
#     duration = models.DurationField()
#     negative_marking = models.BooleanField(default=False)
#     questions = models.ManyToManyField(Question, blank=True)
#     scheduled_time = models.DateTimeField()
#     is_in_school = models.BooleanField(default=True)
#     test_id = models.CharField(max_length=20, unique=True, default=generate_8_digit_uuid)

#     class Meta:
#         db_table = 'test'
#         verbose_name = "Test"
#         verbose_name_plural = "Tests"

#     def __str__(self):
#         return self.test_name

# class TestAttempt(models.Model):
#     id = models.AutoField(primary_key=True)
#     student = models.ForeignKey(Student, on_delete=models.CASCADE)
#     test = models.ForeignKey(Test, on_delete=models.CASCADE)
#     start_time = models.DateTimeField()
#     end_time = models.DateTimeField()
#     responses = models.JSONField(default=dict)
#     score = models.FloatField(null=True, blank=True)

#     class Meta:
#         db_table = 'test_attempt'
#         verbose_name = "Test Attempt"
#         verbose_name_plural = "Test Attempts"

#     def __str__(self):
#         return f"{self.student.name} - {self.test.test_name}"

