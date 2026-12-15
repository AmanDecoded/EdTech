import json
import logging
import os
from django.conf import settings
from django.shortcuts import render, redirect
from django.views import View
from django.contrib import messages
from .models import *
from django.http import JsonResponse
from django.contrib.auth import login, authenticate
from datetime import datetime, timedelta
import random
from django.contrib.auth.hashers import make_password
from django.utils.timezone import now
from django.core.files.storage import FileSystemStorage, default_storage
from django.core.paginator import Paginator
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.hashers import make_password
from django.contrib.auth import authenticate, login
from django.db import IntegrityError
from django.db.models import Q
from django.core.mail import send_mail
from django.db import transaction
from rest_framework.pagination import LimitOffsetPagination
from django.db.models import F
from PyPDF2 import PdfReader
from PIL import Image
import io
from django.core.files.base import ContentFile

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError
# from django.core.validators import validate_email
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth.hashers import make_password
from django.contrib.auth import authenticate, login
from rest_framework import status
from django.db import IntegrityError
from django.db.models import Q
from django.core.mail import send_mail
from django.db import transaction
from rest_framework.pagination import LimitOffsetPagination  
from django.db.models import Avg
from django.utils import timezone


"""
APIs for the application 8th Jan 25
"""
   

class StandardPagination(LimitOffsetPagination):
    default_limit = 10
    limit_query_param = 'page_size'
    offset_query_param = 'offset'
    max_limit = 100

    def get_paginated_response(self, data):
        return Response({
            'count': self.count,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data
        })
    
def create_notification(user, message, notification_type, course=None, set=None, answer_submission=None, evaluation=None):
    """
    Utility function to create a notification.
    """
    try:
        notification = UserNotification.objects.create(
            user=user,
            notification_message=message,
            notification_time=timezone.now(),
            type=notification_type,
            course=course,
            set=set,
            answer_submission=answer_submission,
            evaluation=evaluation
        )
        return notification
    except Exception as e:
        print(f"Error creating notification: {str(e)}")
        return None

def generate_otp():
    return str(random.randint(1000, 9999))

def current_time():
    return timezone.now()

def send_otp(phone, user, medium='phone_otp'):
    otp = generate_otp()
    otp_time = current_time()
    print("otp: ",otp)
    last_otp = OtpModel.objects.filter(user=user).first()
    if last_otp:
        # Check if the last OTP time is today
        if last_otp.otp_time.date() == otp_time.date():
            if last_otp.otp_count >= 25:
                return False  # Exceeded daily OTP limit
            else:
                # Increment the OTP count and update the OTP
                last_otp.otp_count += 1
                last_otp.otp = otp
                last_otp.otp_time = otp_time
                last_otp.save()
        else:
            # If the last OTP time is not today, reset the count and update the OTP
            last_otp.otp_count = 1
            last_otp.otp = otp
            last_otp.otp_time = otp_time
            last_otp.save()
    else:
        # Create a new OTP record if none exists
        OtpModel.objects.create(
            user=user,
            # phone=phone,
            otp=otp,
            otp_time=otp_time,
            otp_count=1
        )

    # API integration for sending OTP can be applied here
    if medium == 'phone_otp':
        pass
        # send_sms(phone, otp)
    elif medium == 'email_otp':
        subject = "Your OTP Code"
        message = f"Your OTP code is: {otp}"
        recipient_list = [user.email]  # Assuming the User model has an 'email' field
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, recipient_list)
        print(f"OTP {otp} sent to {user.email}")
    print(f"OTP {otp} sent to {phone}")
    return otp    

def verify_otp(user, otp):
    c_time = timezone.now()
    otp_instance = OtpModel.objects.filter(user=user, otp=otp).first()
    
    if otp_instance and otp_instance.otp_time + timezone.timedelta(minutes=5) > c_time:
        return True
    else:
        return False

import boto3  
from urllib.parse import quote

def upload_file(file, file_path):
    if hasattr(settings, 'AWS_ACCESS_KEY_ID') and settings.AWS_ACCESS_KEY_ID:
        # Upload to S3
        try:
        # Initialize the S3 client
            s3 = boto3.client('s3', 
                            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY)
            
            # Get the bucket name from settings
            bucket_name = settings.AWS_STORAGE_BUCKET_NAME
            
            # URL encode the file path to use as the S3 key
            s3_key = quote(file_path)
            
            # Upload the file to S3
            s3.upload_fileobj(file, bucket_name, s3_key)
            
            # Return the S3 key (file path in S3)
            return s3_key
        
        except Exception as e:
            # Handle any errors that occur during the upload
            print(f"Error uploading file to S3: {e}")
            raise
        # file_url = f"https://{bucket_name}.s3.amazonaws.com/{file_path}"
    else:
        # Save to local media folder
        media_path = os.path.join(settings.MEDIA_ROOT, file_path)
        os.makedirs(os.path.dirname(media_path), exist_ok=True)  # Ensure directories exist

        with open(media_path, 'wb') as destination:
            for chunk in file.chunks():
                destination.write(chunk)

        file_url = os.path.join(settings.MEDIA_URL, file_path)  # Generate local file URL

    return file_url

def get_base_url():
    return settings.BASE_URL

    
class RegisterAPIView(APIView):
    def post(self, request):
        phone = request.data.get('phone')
        email = request.data.get('email')
        fullname = request.data.get('fullname')
        password = request.data.get('password')
    

        print('post req')

        if not phone or not email:
            raise ValidationError({'message': 'Phone/Email is required', 'status': 'error'})

        try:
            user = None
            phone = None
            email = None

            if User.objects.filter(Q(phone=phone) | Q(email=email)).exists():
                return Response({'message': 'Email or phone already registered, try loging in using otp', 'status': 'error'}, status=status.HTTP_400_BAD_REQUEST)
            
            else:
                # Create user
                password = make_password(password)
                user = User.objects.create(
                    phone=phone,
                    email=email,
                    date_joined=timezone.now(),
                    username=phone,
                    is_active=True,
                    password=password,
                    fullname=fullname
                )
              
                user.save()
                if phone:
                    send_otp(phone, user, medium = 'phone_otp')
                if email:
                    send_otp(email, user, medium = 'email_otp')
                otp = OtpModel.objects.filter(user=user).first().otp
                return Response({
                    'message': 'OTP sent for registration and login.',
                    'status': 'success',
                    'data': {
                        'email': email,
                        'phone': phone,
                        'otp':otp #temporary for testing only
                    }
                }, status=status.HTTP_200_OK)

        

        except Exception as e:
            return Response({'message': str(e), 'status': 'error'}, status=status.HTTP_400_BAD_REQUEST)


class LoginAPIView(APIView):
    def post(self, request):
        phone_or_email = request.data.get('phone_or_email')
        password = request.data.get('password')

        print('post req')

        
        if not phone_or_email:
            raise ValidationError({'message': 'Phone/Email is required', 'status': 'error'})

        try:
            user = None
            phone = None
            email = None

            if "@" in phone_or_email:
                # Treat as email
                email = phone_or_email
                user = User.objects.filter(email=email).first()
                if user:
                    if password:
                        if user.check_password(password):
                            login(request, user)

                            tokens = RefreshToken.for_user(user)
                            return Response({
                                'message': 'Login successful!',
                                'status': True,
                                'data': {
                                    'profile': {
                                        'fullname': user.fullname,
                                        'email': user.email,
                                        'phone': user.phone,
                                        'user_role': user.user_role.role_name if user.user_role else None
                                    },
                                    'tokens': {
                                        'access': str(tokens.access_token),
                                        'refresh': str(tokens)
                                    }
                                }
                            }, status=status.HTTP_200_OK)
                        else:
                            return Response({
                                'message': 'Invalid password.',
                                'status': 'error',
                                'data': None
                            }, status=status.HTTP_400_BAD_REQUEST)
                    send_otp(email, user, 'email_otp')
                    otp= OtpModel.objects.filter(user=user).first().otp
                    return Response({
                                    'message': 'OTP sent for login.',
                                    'status': True,
                                    'data': {
                                        'is_registered': True,
                                        'otp':otp #temporary for testing only
                                        }
                                }, status=status.HTTP_200_OK)
            else:
                # Treat as phone number
                phone = phone_or_email
                user = User.objects.filter(phone=phone).first()
                if user:
                    if password:
                        if user.check_password(password):
                            login(request, user)

                            tokens = RefreshToken.for_user(user)
                            return Response({
                                'message': 'Login successful!',
                                'status': True,
                                'data': {
                                    'profile': {
                                        'fullname': user.fullname,
                                        'email': user.email,
                                        'phone': user.phone,
                                        'user_role': user.user_role.role_name if user.user_role else None
                                    },
                                    'tokens': {
                                        'access': str(tokens.access_token),
                                        'refresh': str(tokens)
                                    }
                                }
                            }, status=status.HTTP_200_OK)
                        else:
                            return Response({
                                'message': 'Invalid password.',
                                'status': 'error',
                                'data': None
                            }, status=status.HTTP_400_BAD_REQUEST)
                    send_otp(phone, user, 'phone_otp')
                    otp= OtpModel.objects.filter(user=user).first().otp
                    return Response({
                            'message': 'OTP sent for login.',
                            'status': True,
                            'data': {
                                'is_registered': True,
                                'otp':otp #temporary for testing only
                                }
                        }, status=status.HTTP_200_OK)
             
        except Exception as e:
            logging.error(f"Error while processing phone/email {phone_or_email}: {e}")
            return Response({
                'message': 'An error occurred while processing your request. Please try again later.',
                'status': 'error',
                'data': None
            })
        

class AuthenticateUserAPIView(APIView):
    def post(self, request):
        phone = request.data.get('phone')
        email = request.data.get('email')
        otp = request.data.get('otp')

        if not (phone or email) or not otp:
            return Response({'message': 'Phone/Email and OTP are required', 'status': False, 'data': None})

        user = None

        try:
            if phone:
                user = User.objects.filter(phone=phone).first()
                
            elif email:
                user = User.objects.filter(email=email).first()
                
        except Exception as e:
            logging.error(f"Error: {e}")
            return Response({'message': "An unexpected error occurred.", 'status': False, 'data': None}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        try:
            # Verify OTP
            if not verify_otp(user, otp):
                if email:
                    send_otp(email, user, medium='email_otp')
                elif phone:
                    send_otp(phone, user, medium='phone_otp')
                return Response({'message': 'Invalid or expired OTP.', 'status': False, 'data': {
                            'email': email,
                            'phone': phone
                        }}, status=status.HTTP_400_BAD_REQUEST)

            if user is not None:
                login(request, user)

                tokens = RefreshToken.for_user(user)
                return Response({
                    'message': 'Login successful!',
                    'status': True,
                    'data': {
                        'profile': {
                            'fullname': user.fullname,
                            'email': user.email,
                            'phone': user.phone,
                            'user_role': user.user_role.role_name if user.user_role else None
                        },
                        'tokens': {
                            'access': str(tokens.access_token),
                            'refresh': str(tokens)
                        }
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({'message': 'Authentication failed.', 'status': False, 'data': None}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            logging.error(f"Error while processing phone/email: {e}")
            return Response({
                'message': 'An error occurred while processing your request. Please try again later.',
                'status': False,
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class TagsView(APIView):
    def get(self, request):
        try:
            tags = TagsMaster.objects.all()
            tag_list = [{'id': tag.id, 'name': tag.tag_name} for tag in tags]

            return Response({
                'message': 'Tags retrieved successfully.',
                'status': True,
                'data': tag_list
            })
        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request. Please try again later.',
                'status': False,
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class ContentTypeListView(APIView):
    def get(self, request):
        try:
            content_types = ContentTypeMaster.objects.values('id', 'content_type')
            return Response({
                'success': True,
                'message': 'Content types retrieved successfully.',
                'data': list(content_types)
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'success': False,
                'message': 'An error occurred while retrieving content types.',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class RelatedExamListView(APIView):
    def get(self, request):
        try:
            related_exams = ExamMaster.objects.values('id', 'exam_name')
            return Response({
                'success': True,
                'message': 'Related exams retrieved successfully.',
                'data': list(related_exams)
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'success': False,
                'message': 'An error occurred while retrieving related exams.',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ExamTypeListView(APIView):
    def get(self, request):
        try:
            exam_types = ExamTypeMaster.objects.values('id', 'exam_type_name')
            return Response({
                'success': True,
                'message': 'Exam types retrieved successfully.',
                'data': list(exam_types)
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'success': False,
                'message': 'An error occurred while retrieving exam types.',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class QuestionCategoryView(APIView):
    def get(self, request):
        try:
            categories = QuestionCategoryMaster.objects.all()
            data = [{'id': cat.id, 'name': cat.question_type} for cat in categories]

            return Response({'message': 'Question categories retrieved successfully.', 'success': True, 'data': data}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'success': False, 'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



class PaginatedDailycaView(APIView):
    pagination_class = StandardPagination()

    def post(self, request):
        try:
            print('here')
            tags = request.data.get('tags', [])  
            to_date = request.data.get('to_date')  
            from_date = request.data.get('from_date')  
            month = request.data.get('month')  

            daily_content = DailyContentModel.objects.all().order_by('-upload_time')

            print('count: ',daily_content.count())

            if tags:
                daily_content = daily_content.filter(tags__id__in=tags).distinct()

            if from_date:
                from_date = datetime.strptime(from_date, '%Y-%m-%d')
                daily_content = daily_content.filter(upload_time__gte=from_date)

            if to_date:
                to_date = datetime.strptime(to_date, '%Y-%m-%d')
                daily_content = daily_content.filter(upload_time__lte=to_date)

            if month:
                daily_content = daily_content.filter(upload_time__month=month)

            paginator = self.pagination_class
            result_page = paginator.paginate_queryset(daily_content, request)

            content_list = [{
                'id': content.id,
                'news_content': content.news_content,
                'related_question': content.related_question,
                'tags': ', '.join([tag.tag_name for tag in content.tags.all()]),
                'upload_time': content.upload_time
            } for content in result_page]

            return paginator.get_paginated_response({
                'message': 'Daily content retrieved successfully.',
                'status': True,
                'data': content_list
            })

        except Exception as e:
            print('Exception: ',e)
            return Response({
                'message': 'An error occurred while processing your request. Please try again later.',
                'status': False,
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AddDailycaView(APIView):

    # Function to save uploaded files
    def save_file(file, name):
        if file:
            relative_path = f'Question Images/MCQ/{name}'
            absolute_path = os.path.join(settings.MEDIA_ROOT, relative_path)
            os.makedirs(os.path.dirname(absolute_path), exist_ok=True)
            with open(absolute_path, 'wb+') as dest:
                for chunk in file.chunks():
                    dest.write(chunk)
            return relative_path
        return None
    
    def post(self, request):
        try:
            # Extract data from the request
            news_content = request.data.get('news')
            related_questions_data = request.data.getlist('relatedQuestions', [])  # List of question data
            tags = request.data.getlist('tags', [])
            upload_by = request.user  # Assuming authentication is implemented and request.user is available

            # Validate required fields
            if not news_content:
                return Response({
                    'message': 'News content is required.',
                    'status': False,
                    'data': None
                }, status=status.HTTP_400_BAD_REQUEST)

            # Create a new DailyContentModel instance
            daily_content = DailyContentModel.objects.create(
                news_content=news_content,
                upload_time=now(),
                upload_by=upload_by
            )

            # Add tags to the content
            for tag_id in tags:
                try:
                    tag = TagsMaster.objects.get(id=tag_id)
                    daily_content.tags.add(tag)
                except TagsMaster.DoesNotExist:
                    pass

            # Process related questions
            created_questions = []
            for question_data in related_questions_data:
                question_type = 'mcq' if question_data.get('mcq') else 'subjective'
                question_text = question_data.get('question_text')

                if not question_text:
                    # return Response({
                    #     'message': 'Question text is required for all questions.',
                    #     'status': False,
                    #     'data': None
                    # }, status=status.HTTP_400_BAD_REQUEST)
                    pass

                question_category = QuestionCategoryMaster.objects.filter(question_type='Current Affairs').first()

                # Create question instance
                question = Question.objects.create(
                    question=question_text,
                    qn_category=question_category,
                    explanation=question_data.get('explanation'),
                    # qn_type=ExamTypeMaster.objects.filter(name='MCQ').first() if question_type == 'mcq' else None,
                    option_a=question_data.get('option_a') if question_type == 'mcq' else None,
                    option_b=question_data.get('option_b') if question_type == 'mcq' else None,
                    option_c=question_data.get('option_c') if question_type == 'mcq' else None,
                    option_d=question_data.get('option_d') if question_type == 'mcq' else None,
                    correct_option=question_data.get('correct_option') if question_type == 'mcq' else None,
                    qn_image_path=question_data.get('question_image') if question_type == 'mcq' else None,
                    option_a_image_path=question_data.get('option_a_image') if question_type == 'mcq' else None,
                    option_b_image_path=question_data.get('option_b_image') if question_type == 'mcq' else None,
                    option_c_image_path=question_data.get('option_c_image') if question_type == 'mcq' else None,
                    option_d_image_path=question_data.get('option_d_image') if question_type == 'mcq' else None,
                    is_mcq= question_type == 'mcq'
                )

                if question_data.get('question_image'):
                    question.qn_image_path = self.save_file(question_data.get('question_image'), f'{question.id}_question')

                if question_data.get('option_a_image'):
                    question.option_a_image_path = self.save_file(question_data.get('option_a_image'), f'{question.id}_option_a')

                if question_data.get('option_b_image'):
                    question.option_b_image_path = self.save_file(question_data.get('option_b_image'), f'{question.id}_option_b')

                if question_data.get('option_c_image'):
                    question.option_c_image_path = self.save_file(question_data.get('option_c_image'), f'{question.id}_option_c')

                if question_data.get('option_d_image'):
                    question.option_d_image_path = self.save_file(question_data.get('option_d_image'), f'{question.id}_option_d')

                created_questions.append(question)
                daily_content.related_questions.add(question)

            daily_content.save()

            # Prepare response data
            tag_names = ', '.join([tag.tag_name for tag in daily_content.tags.all()])
            question_data = [
                {
                    'id': q.id,
                    'question': q.question,
                    'type': 'MCQ' if q.qn_type and q.qn_type.name.lower() == 'mcq' else 'Subjective'
                } for q in created_questions
            ]

            return Response({
                'message': 'Content and questions added successfully!',
                'status': True,
                'data': {
                    'id': daily_content.id,
                    'news_content': daily_content.news_content,
                    'related_questions': question_data,
                    'tags': tag_names,
                    'upload_time': daily_content.upload_time,
                    'uploaded_by': daily_content.upload_by.username if daily_content.upload_by else None
                }
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request. Please try again later.',
                'status': False,
                'data': None,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        
class EditDailycaView(APIView):
    def get_object(self, pk):
        try:
            return DailyContentModel.objects.get(id=pk)
        except DailyContentModel.DoesNotExist:
            return None

    def post(self, request):
        try:
            content_id = request.data.get('content_id')
            delete_entry = request.data.get('delete_entry', False)

            # Fetch the content object
            daily_content = self.get_object(content_id)
            if not daily_content:
                return Response({
                    'message': 'Daily content not found.',
                    'status': False,
                    'data': None
                }, status=status.HTTP_404_NOT_FOUND)

            if delete_entry:
                # Delete the entry
                daily_content.delete()
                return Response({
                    'message': 'Content deleted successfully!',
                    'status': True,
                    'data': None
                }, status=status.HTTP_200_OK)

            # Extract data from request
            news_content = request.data.get('news', daily_content.news_content)
            related_question = request.data.get('relatedQuestion', daily_content.related_question)
            upload_by_id = request.data.get('uploadBy', daily_content.upload_by.id if daily_content.upload_by else None)
            remove_tag_ids = request.data.getlist('remove_tag_ids', [])
            add_tags_ids = request.data.getlist('add_tag_ids', [])

            # Update fields
            daily_content.news_content = news_content
            daily_content.related_question = related_question

            if upload_by_id:
                try:
                    uploader = User.objects.get(id=upload_by_id)
                    daily_content.upload_by = uploader
                except User.DoesNotExist:
                    return Response({
                        'message': f'User with ID {upload_by_id} not found.',
                        'status': False,
                        'data': None
                    }, status=status.HTTP_400_BAD_REQUEST)

            # Clear and update tags
            for tag in daily_content.tags.all():
                if str(tag.id) in remove_tag_ids:
                    daily_content.tags.remove(tag)
            for tag_id in add_tags_ids:
                try:
                    tag = TagsMaster.objects.get(id=tag_id)
                    daily_content.tags.add(tag)
                except TagsMaster.DoesNotExist:
                    return Response({
                        'message': f'Tag with ID {tag_id} not found.',
                        'status': False,
                        'data': None
                    }, status=status.HTTP_400_BAD_REQUEST)

            daily_content.save()

            # Prepare response data
            tag_names = ', '.join([tag.tag_name for tag in daily_content.tags.all()])
            uploader_name = daily_content.upload_by.username if daily_content.upload_by else None

            return Response({
                'message': 'Content updated successfully!',
                'status': True,
                'data': {
                    'id': daily_content.id,
                    'news_content': daily_content.news_content,
                    'related_question': daily_content.related_question,
                    'tags': tag_names,
                    'upload_by': uploader_name,
                    'upload_time': daily_content.upload_time
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request. Please try again later.',
                'status': False,
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class UploadContentView(APIView):
    def post(self, request):
        try:
            # Extract data from the request
            content_name = request.data.get('content_name')
            content_year = request.data.get('year')
            related_exam_id = request.data.get('related_exam')
            exam_type_id = request.data.get('exam_type')
            standard = request.data.get('content_std')
            content_type_ids = request.data.getlist('type')
            file = request.FILES.get('file')

            # Ensure required fields are provided
            if not content_name or not content_type_ids or not file:
                return Response({'success': False, 'message': "Please fill in all required fields."}, status=status.HTTP_400_BAD_REQUEST)

            # Retrieve the content type and decide the folder
            try:
                content_type_obj = ContentTypeMaster.objects.get(id=content_type_ids[0])  # Assuming one content type
                content_type_name = content_type_obj.content_type
            except ContentTypeMaster.DoesNotExist:
                return Response({'success': False, 'message': "Content type not found."}, status=status.HTTP_400_BAD_REQUEST)

            # Define the folder paths relative to MEDIA_ROOT
            folder_map = {
                'PYQ': 'PYQ',
                'NCERT': 'NCERT',
                'Weekly Magzine': 'Weekly Magzine',
                'Monthly Magzine': 'Monthly Magzine',
                'Reading Material': 'Reading Material',
                'PractiseIAS Release': 'PractiseIAS Release',
                'Misc': 'Misc'
            }

            # Determine the directory for file storage based on content type
            folder_name = folder_map.get(content_type_name, 'Misc')  # Default to 'Misc' if not found
            folder_path = os.path.join(settings.MEDIA_ROOT, folder_name)

            # Save the file to the respective folder
            fs = FileSystemStorage(location=folder_path)
            filename = fs.save(file.name, file)
            file_url = os.path.join(folder_name, filename)  # Relative file path for saving in DB

            # Create a new content instance
            content_instance = ContentModel(
                content_name=content_name,
                content_year=content_year,
                related_standard=standard,
                related_exam_id=related_exam_id,
                exam_type_id=exam_type_id,
                file_path=file_url,
                upload_time=now(),
                # Uncomment if user authentication is enabled
                # upload_by=request.user
            )
            content_instance.save()

            return Response({'success': True, 'message': "Content uploaded successfully!"}, status=status.HTTP_201_CREATED)

        except FileNotFoundError:
            return Response({'success': False, 'message': "File could not be saved. Please try again."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except Exception as e:
            print('exception: ', e)
            return Response({'success': False, 'message': f"An error occurred: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
class AddQuestionAPIView(APIView):
    
    def post(self, request, *args, **kwargs):
        data = request.data
        files = request.FILES
        uploaded_files = {}

        # Handle file uploads for question image and options (if any)
        for key, file in files.items():
            if key.endswith("_image_path"):
                file_path = f"questions/{key}_{file.name}"
                uploaded_files[key] = upload_file(file, file_path)

        # Add uploaded file URLs into request data
        for key, url in uploaded_files.items():
            data[key] = url

        try:
            # Convert foreign key fields from IDs to actual model instances
            if data.get('qn_category'):
                data['qn_category'] = QuestionCategoryMaster.objects.get(id=data['qn_category'])
            if data.get('qn_type'):
                data['qn_type'] = ExamTypeMaster.objects.get(id=data['qn_type'])
            if data.get('related_exam'):
                data['related_exam'] = ExamMaster.objects.get(id=data['related_exam'])
            if data.get('related_subject'):
                data['related_subject'] = SubjectMaster.objects.get(id=data['related_subject'])

            # Convert Many-to-Many fields
            if data.get('tags'):
                data['tags'] = TagsMaster.objects.filter(id__in=data['tags'])
            if data.get('subtopic'):
                data['subtopic'] = SubTopicMaster.objects.filter(id__in=data['subtopic'])

            # Determine question type
            is_mcq = data.get('is_mcq', False)  # Default to False if not provided

            # Start atomic transaction to ensure data integrity
            with transaction.atomic():
                if is_mcq:  # **MCQ Question**
                    question = Question.objects.create(
                        qn_category=data.get('qn_category'),
                        qn_type=data.get('qn_type'),
                        related_exam=data.get('related_exam'),
                        year=data.get('year'),
                        month=data.get('month'),
                        question=data.get('question'),
                        qn_image_path=data.get('qn_image_path'),
                        option_a=data.get('option_a'),
                        option_b=data.get('option_b'),
                        option_c=data.get('option_c'),
                        option_d=data.get('option_d'),
                        option_e=data.get('option_e'),
                        correct_option=data.get('correct_option'),
                        option_a_image_path=data.get('option_a_image_path'),
                        option_b_image_path=data.get('option_b_image_path'),
                        option_c_image_path=data.get('option_c_image_path'),
                        option_d_image_path=data.get('option_d_image_path'),
                        option_e_image_path=data.get('option_e_image_path'),
                        related_subject=data.get('related_subject'),
                        explanation=data.get('explanation'),
                        is_mcq=True,
                    )
                else:  # **Subjective Question**
                    question = Question.objects.create(
                        qn_category=data.get('qn_category'),
                        qn_type=data.get('qn_type'),
                        related_exam=data.get('related_exam'),
                        year=data.get('year'),
                        month=data.get('month'),
                        question=data.get('question'),
                        qn_image_path=data.get('qn_image_path'),
                        related_subject=data.get('related_subject'),
                        explanation=data.get('explanation'),
                        is_mcq=False,
                    )

                # Set Many-to-Many relationships
                question.tags.set(data.get('tags', []))
                question.subtopic.set(data.get('subtopic', []))

                question.save()

            return Response({"message": "Question added successfully", "question_id": question.id}, status=status.HTTP_201_CREATED)

        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({"error": "An error occurred while adding the question."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class PaginatedMCQView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            print('here1111111')
            mcqs = Question.objects.filter(is_mcq = True).order_by('id')  # Filtering MCQs

            paginator = self.pagination_class
            result_page = paginator.paginate_queryset(mcqs, request)

            mcqs_list = [
                {
                    'id': mcq.id,
                    'question': mcq.question,
                    'qn_category': mcq.qn_category.question_type if mcq.qn_category else None,
                }
                for mcq in result_page
            ]

            return paginator.get_paginated_response({
                'message': 'MCQs retrieved successfully.',
                'status': True,
                'data': mcqs_list
            })

        except Exception as e:
            print('exception: ', e)
            return Response({
                'message': 'An error occurred while processing your request. Please try again later.',
                'status': False,
                'data': None
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class SetAPIView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            sets = Set.objects.all().order_by('-id')
            paginator = self.pagination_class
            result_page = paginator.paginate_queryset(sets, request)

            sets_list = [
                {
                    'id': s.id,
                    'set_name': s.set_name,
                    'set_syllabus': s.set_syllabus,
                    'exam_type': s.exam_type.exam_type if s.exam_type else None,
                    'exam': s.exam.exam_name if s.exam else None,
                    'subject': s.subject.subject_name if s.subject else None,
                    'tags': s.tags.tag_name if s.tags else None,
                    'no_of_questions': s.no_of_questions,
                    'set_category': s.set_category,
                    'isactive': s.isactive,
                    'is_gs': s.is_gs,
                    'is_csat': s.is_csat,
                    'is_current': s.is_current,
                    'is_optional': s.is_optional,
                    'marks_per_question': s.marks_per_question,
                    'is_negative': s.is_negative,
                }
                for s in result_page
            ]

            return paginator.get_paginated_response(sets_list)
        except Exception as e:
            return Response({'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        try:
            # Retrieve all the necessary data from the request
            set_name = request.data.get('set_name')
            set_syllabus = request.data.get('set_syllabus', '')
            exam_type_id = request.data.get('exam_type')
            exam_id = request.data.get('exam')
            subject_id = request.data.get('subject')
            tags_id = request.data.get('tags')
            no_of_questions = request.data.get('no_of_questions')
            set_category = request.data.get('set_category')
            isactive = request.data.get('isactive', True)
            is_gs = request.data.get('is_gs', False)
            is_csat = request.data.get('is_csat', False)
            is_current = request.data.get('is_current', False)
            is_optional = request.data.get('is_optional', False)
            marks_per_question = request.data.get('marks_per_question', 2.0)
            is_negative = request.data.get('is_negative', True)

            # Validate required fields
            if not set_name:
                return Response({'message': "Set name is required.", 'status': False, 'data': None}, status=status.HTTP_400_BAD_REQUEST)

            # Create new set object
            new_set = Set.objects.create(
                set_name=set_name,
                set_syllabus=set_syllabus,
                exam_type_id=exam_type_id,
                exam_id=exam_id,
                subject_id=subject_id,
                tags_id=tags_id,
                no_of_questions=no_of_questions,
                set_category=set_category,
                isactive=isactive,
                is_gs=is_gs,
                is_csat=is_csat,
                is_current=is_current,
                is_optional=is_optional,
                marks_per_question=marks_per_question,
                is_negative=is_negative,
            )

            # Return success response
            return Response(
                            {'message': "Set created successfully.", 
                             'status': True, 
                             'data': 
                             {
                                 'id': new_set.id
                                 }
                                 }, status=status.HTTP_201_CREATED)
        
        except Exception as e:
            print('exception: ', e)
            return Response({'message': 'Something went wrong', 'status': False, 'data': None}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        

class SetDetailAPIView(APIView):
    def post(self, request):
        try:
            # Fetch the set instance by ID
            set_id = request.data.get('set_id')
            set_instance = Set.objects.filter(id=set_id).first()
            
            if not set_instance:
                return Response({'message': "Set not found.", 'status': False, 'data': None}, status=status.HTTP_404_NOT_FOUND)

            # Check for delete_set in the request body
            delete_set = request.data.get('delete_set', False)

            if delete_set:
                # Handle deletion of the set
                set_instance.delete()
                return Response({'message': "Set deleted successfully.", 'status': True, 'data': None}, status=status.HTTP_200_OK)

            # Only update the fields provided in the request
            set_name = request.data.get('set_name', set_instance.set_name)
            set_syllabus = request.data.get('set_syllabus', set_instance.set_syllabus)
            exam_type_id = request.data.get('exam_type', set_instance.exam_type_id)
            exam_id = request.data.get('exam', set_instance.exam_id)
            subject_id = request.data.get('subject', set_instance.subject_id)
            tags_id = request.data.get('tags', set_instance.tags_id)
            no_of_questions = request.data.get('no_of_questions', set_instance.no_of_questions)
            set_category = request.data.get('set_category', set_instance.set_category)
            isactive = request.data.get('isactive', set_instance.isactive)
            is_gs = request.data.get('is_gs', set_instance.is_gs)
            is_csat = request.data.get('is_csat', set_instance.is_csat)
            is_current = request.data.get('is_current', set_instance.is_current)
            is_optional = request.data.get('is_optional', set_instance.is_optional)
            marks_per_question = request.data.get('marks_per_question', set_instance.marks_per_question)
            is_negative = request.data.get('is_negative', set_instance.is_negative)

            # Conditionally update only provided fields
            if set_name is not None:
                set_instance.set_name = set_name
            if set_syllabus is not None:
                set_instance.set_syllabus = set_syllabus
            if exam_type_id is not None:
                set_instance.exam_type_id = exam_type_id
            if exam_id is not None:
                set_instance.exam_id = exam_id
            if subject_id is not None:
                set_instance.subject_id = subject_id
            if tags_id is not None:
                set_instance.tags_id = tags_id
            if no_of_questions is not None:
                set_instance.no_of_questions = no_of_questions
            if set_category is not None:
                set_instance.set_category = set_category
            if isactive is not None:
                set_instance.isactive = isactive
            if is_gs is not None:
                set_instance.is_gs = is_gs
            if is_csat is not None:
                set_instance.is_csat = is_csat
            if is_current is not None:
                set_instance.is_current = is_current
            if is_optional is not None:
                set_instance.is_optional = is_optional
            if marks_per_question is not None:
                set_instance.marks_per_question = marks_per_question
            if is_negative is not None:
                set_instance.is_negative = is_negative

            # Save the updated set
            set_instance.save()

            return Response({'message': "Set updated successfully."}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'message': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class StudentPerformanceReportAPIView(APIView):
    def get(self, request):
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, status=status.HTTP_401_UNAUTHORIZED)

            # Get query parameters
            start_date = request.query_params.get('start_date')
            end_date = request.query_params.get('end_date')
            subject = request.query_params.get('subject')
            detailed_analysis = request.query_params.get('detailed', 'false').lower() == 'true'

            # Base querysets
            mcq_qs = StudentMcqPerformance.objects.filter(user=user)
            answer_qs = AnswerSubmission.objects.filter(submitted_by=user)

            # Apply date range filter
            if start_date and end_date:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
                mcq_qs = mcq_qs.filter(date__range=[start_date, end_date])
                answer_qs = answer_qs.filter(submission_time__date__range=[start_date, end_date])

            # Apply subject filter
            if subject:
                # Map subject names to model fields
                subject_field_map = {
                    'ancient_history': ('ancient_history_attempt', 'ancient_history_correct'),
                    'medieval_history': ('medieval_history_attempt', 'medieval_history_correct'),
                    # Add other subjects here
                }
                if subject in subject_field_map:
                    attempt_field, correct_field = subject_field_map[subject]
                    mcq_qs = mcq_qs.annotate(
                        attempt=F(attempt_field),
                        correct=F(correct_field)
                    )
                answer_qs = answer_qs.filter(subject__subject_name__icontains=subject)

            # Get MCQ performance
            mcq_performance = mcq_qs.order_by('-date')
            mcq_data = [{
                'date': perf.date.strftime('%Y-%m-%d'),
                'ancient_history': {
                    'attempt': perf.ancient_history_attempt,
                    'correct': perf.ancient_history_correct,
                    'accuracy': round(perf.ancient_history_correct / perf.ancient_history_attempt * 100, 2) 
                        if perf.ancient_history_attempt > 0 else 0
                },
                # Add other subjects similarly
                'total_attempts': sum([
                    perf.ancient_history_attempt,
                    perf.medieval_history_attempt,
                    # Add other subjects
                ]),
                'total_correct': sum([
                    perf.ancient_history_correct,
                    perf.medieval_history_correct,
                    # Add other subjects
                ])
            } for perf in mcq_performance]

            # Get answer submission performance
            answer_performance = answer_qs.order_by('-submission_time')
            answer_data = [{
                'date': sub.submission_time.strftime('%Y-%m-%d'),
                'exam': sub.exam.exam_name if sub.exam else None,
                'subject': sub.subject.subject_name if sub.subject else None,
                'type': 'Essay' if sub.is_essay else 'GS' if sub.is_gs else 'Optional',
                'evaluation_status': sub.evaluation_status,
                'marks': Evaluation.objects.filter(answer_sheet=sub).values('marks_given', 'out_of_total').first(),
                'questions': self.get_question_analysis(sub) if detailed_analysis else None
            } for sub in answer_performance]

            # Comparative analysis
            comparison_data = self.get_comparative_analysis(mcq_performance, answer_performance)

            return Response({
                'message': 'Performance data retrieved successfully',
                'status': True,
                'data': {
                    'mcq_performance': mcq_data,
                    'answer_performance': answer_data,
                    'comparison': comparison_data,
                    'graph_data': self.prepare_graph_data(mcq_performance, answer_performance)
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get_question_analysis(self, submission):
        # Implement detailed question analysis
        return {
            'total_questions': submission.answer_count,
            'correct_answers': 0,  # Implement based on your evaluation logic
            'incorrect_answers': 0,
            'time_spent': 0,
            'difficulty_breakdown': {}
        }

    def get_comparative_analysis(self, mcq_performance, answer_performance):
        # Implement comparison with previous attempts
        return {
            'mcq': {
                'improvement': 0,
                'accuracy_trend': [],
                'attempts_trend': []
            },
            'answers': {
                'marks_trend': [],
                'evaluation_time_trend': []
            }
        }

    def prepare_graph_data(self, mcq_performance, answer_performance):
        # Prepare data for graphical representation
        return {
            'mcq': {
                'accuracy_over_time': [],
                'attempts_over_time': []
            },
            'answers': {
                'marks_over_time': [],
                'evaluation_time_over_time': []
            }
        }

class SetAttemptAPIView(APIView):
    def post(self, request):
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, 
                              status=status.HTTP_401_UNAUTHORIZED)

            data = request.data
            set_id = data.get('set_id')
            responses = data.get('responses', {})
            doubtful_questions = data.get('doubtful_questions', [])

            if not set_id:
                return Response({'message': 'Set ID is required', 'status': False}, 
                              status=status.HTTP_400_BAD_REQUEST)

            try:
                set_instance = Set.objects.get(id=set_id)
            except Set.DoesNotExist:
                return Response({'message': 'Set not found', 'status': False}, 
                              status=status.HTTP_404_NOT_FOUND)

            # Calculate attempt count
            attempt_count = SetAttempt.objects.filter(
                user=user,
                related_set=set_instance
            ).count() + 1

            # Create new attempt
            attempt = SetAttempt.objects.create(
                user=user,
                related_set=set_instance,
                attempt_count=attempt_count,
                user_answer_response=responses,
                doubtful_responses=doubtful_questions
            )

            # Calculate performance metrics
            performance = self.calculate_performance(attempt, set_instance)

            return Response({
                'message': 'Set attempt recorded successfully',
                'status': True,
                'data': {
                    'attempt_id': attempt.id,
                    'performance': performance
                }
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request):
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, 
                              status=status.HTTP_401_UNAUTHORIZED)

            set_id = request.query_params.get('set_id')
            attempt_id = request.query_params.get('attempt_id')

            if attempt_id:
                # Get specific attempt details
                try:
                    attempt = SetAttempt.objects.get(id=attempt_id, user=user)
                    return Response({
                        'message': 'Attempt details retrieved successfully',
                        'status': True,
                        'data': self.get_attempt_details(attempt)
                    })
                except SetAttempt.DoesNotExist:
                    return Response({'message': 'Attempt not found', 'status': False}, 
                                  status=status.HTTP_404_NOT_FOUND)
            elif set_id:
                # Get all attempts for a specific set
                attempts = SetAttempt.objects.filter(
                    user=user,
                    related_set_id=set_id
                ).order_by('-attempt_date')
                
                attempt_data = [self.get_attempt_summary(attempt) for attempt in attempts]
                
                return Response({
                    'message': 'Set attempts retrieved successfully',
                    'status': True,
                    'data': attempt_data
                })
            else:
                return Response({'message': 'Set ID or Attempt ID is required', 'status': False}, 
                              status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def calculate_performance(self, attempt, set_instance):
        # Get all questions in the set
        questions = set_instance.set_questions.all()
        total_questions = questions.count()
        
        # Calculate correct answers
        correct_count = 0
        for question in questions:
            user_answer = attempt.user_answer_response.get(str(question.id))
            if user_answer == question.correct_option:
                correct_count += 1

        # Calculate accuracy
        accuracy = round((correct_count / total_questions) * 100, 2) if total_questions > 0 else 0

        return {
            'total_questions': total_questions,
            'correct_answers': correct_count,
            'incorrect_answers': total_questions - correct_count,
            'accuracy': accuracy,
            'doubtful_questions': len(attempt.doubtful_responses)
        }

    def get_attempt_details(self, attempt):
        set_instance = attempt.related_set
        questions = set_instance.set_questions.all()
        
        question_data = []
        for question in questions:
            user_answer = attempt.user_answer_response.get(str(question.id))
            is_doubtful = str(question.id) in attempt.doubtful_responses
            
            question_data.append({
                'question_id': question.id,
                'question_text': question.question,
                'user_answer': user_answer,
                'correct_answer': question.correct_option,
                'is_correct': user_answer == question.correct_option,
                'is_doubtful': is_doubtful
            })

        return {
            'attempt_id': attempt.id,
            'set_id': set_instance.id,
            'set_name': set_instance.set_name,
            'attempt_date': attempt.attempt_date,
            'performance': self.calculate_performance(attempt, set_instance),
            'questions': question_data
        }

    def get_attempt_summary(self, attempt):
        set_instance = attempt.related_set
        return {
            'attempt_id': attempt.id,
            'set_id': set_instance.id,
            'set_name': set_instance.set_name,
            'attempt_date': attempt.attempt_date,
            'performance': self.calculate_performance(attempt, set_instance)
        }

class UserInterestAPIView(APIView):
    def post(self, request):
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, 
                              status=status.HTTP_401_UNAUTHORIZED)

            data = request.data
            course_ids = data.get('course_ids', [])
            exam_ids = data.get('exam_ids', [])
            keywords = data.get('keywords', {})

            # Get or create user interest record
            user_interest, created = UserInterest.objects.get_or_create(user=user)

            # Update courses of interest
            if course_ids:
                courses = Courses.objects.filter(id__in=course_ids)
                user_interest.course_of_interest.add(*courses)

            # Update exams of interest
            if exam_ids:
                exams = ExamMaster.objects.filter(id__in=exam_ids)
                user_interest.exam_of_interest.add(*exams)

            # Update keyword searches
            if keywords:
                existing_keywords = user_interest.keyword_searched or {}
                existing_keywords.update(keywords)
                user_interest.keyword_searched = existing_keywords

            user_interest.save()

            return Response({
                'message': 'User interests updated successfully',
                'status': True,
                'data': {
                    'user_id': user.id,
                    'courses': list(user_interest.course_of_interest.values_list('id', flat=True)),
                    'exams': list(user_interest.exam_of_interest.values_list('id', flat=True)),
                    'keywords': user_interest.keyword_searched
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request):
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, 
                              status=status.HTTP_401_UNAUTHORIZED)

            # Get user interest record
            user_interest = UserInterest.objects.filter(user=user).first()

            if not user_interest:
                return Response({
                    'message': 'No interests found for this user',
                    'status': True,
                    'data': None
                })

            return Response({
                'message': 'User interests retrieved successfully',
                'status': True,
                'data': {
                    'user_id': user.id,
                    'courses': list(user_interest.course_of_interest.values('id', 'coursename')),
                    'exams': list(user_interest.exam_of_interest.values('id', 'exam_name')),
                    'keywords': user_interest.keyword_searched,
                    'timestamp': user_interest.timestamp
                }
            })

        except Exception as e:
            return Response({
                'message': 'An error occurred while processing your request',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CourseAPIView(APIView):
    def post(self, request):
        """Create a new course"""
        try:
            data = request.data
            course = Courses.objects.create(
                coursetype=data.get('coursetype'),
                relatedExam_id=data.get('relatedExam'),
                exam_type_id=data.get('exam_type'),
                coursename=data.get('coursename'),
                description=data.get('description'),
                course_price=data.get('course_price'),
                is_static=data.get('is_static', False),
                is_pre_course=data.get('is_pre_course', False),
                is_mains_course=data.get('is_mains_course', False),
                is_integrated_course=data.get('is_integrated_course', False)
            )
            return Response({
                'message': 'Course created successfully',
                'status': True,
                'data': {
                    'course_id': course.id,
                    'coursename': course.coursename
                }
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'message': 'Error creating course',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def put(self, request):
        """Update an existing course"""
        try:
            course_id = request.data.get('course_id')
            if not course_id:
                return Response({'message': 'Course ID is required', 'status': False}, 
                              status=status.HTTP_400_BAD_REQUEST)

            course = Courses.objects.get(id=course_id)
            for field in ['coursetype', 'relatedExam', 'exam_type', 'coursename', 
                         'description', 'course_price', 'is_static', 'is_pre_course',
                         'is_mains_course', 'is_integrated_course']:
                if field in request.data:
                    setattr(course, field, request.data[field])
            course.save()

            return Response({
                'message': 'Course updated successfully',
                'status': True,
                'data': {
                    'course_id': course.id,
                    'coursename': course.coursename
                }
            })
        except Courses.DoesNotExist:
            return Response({'message': 'Course not found', 'status': False}, 
                          status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'message': 'Error updating course',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request):
        """Delete a course"""
        try:
            course_id = request.data.get('course_id')
            if not course_id:
                return Response({'message': 'Course ID is required', 'status': False}, 
                              status=status.HTTP_400_BAD_REQUEST)

            course = Courses.objects.get(id=course_id)
            course.delete()
            return Response({
                'message': 'Course deleted successfully',
                'status': True
            })
        except Courses.DoesNotExist:
            return Response({'message': 'Course not found', 'status': False}, 
                          status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'message': 'Error deleting course',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request):
        """List courses or get course details"""
        try:
            course_id = request.query_params.get('course_id')
            if course_id:
                # Get course details
                course = Courses.objects.get(id=course_id)
                return Response({
                    'message': 'Course details retrieved successfully',
                    'status': True,
                    'data': {
                        'course_id': course.id,
                        'coursename': course.coursename,
                        'description': course.description,
                        'course_price': course.course_price,
                        'sets': list(course.course_sets.values('id', 'set_name')),
                        'enrollment_count': course.no_of_enrollments,
                        'is_active': course.isactive
                    }
                })
            else:
                # List all courses
                courses = Courses.objects.all()
                return Response({
                    'message': 'Courses retrieved successfully',
                    'status': True,
                    'data': [{
                        'course_id': course.id,
                        'coursename': course.coursename,
                        'description': course.description,
                        'course_price': course.course_price,
                        'enrollment_count': course.no_of_enrollments
                    } for course in courses]
                })
        except Courses.DoesNotExist:
            return Response({'message': 'Course not found', 'status': False}, 
                          status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'message': 'Error retrieving course(s)',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CourseEnrollmentAPIView(APIView):
    def post(self, request):
        """Enroll in a course"""
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, 
                              status=status.HTTP_401_UNAUTHORIZED)

            course_id = request.data.get('course_id')
            if not course_id:
                return Response({'message': 'Course ID is required', 'status': False}, 
                              status=status.HTTP_400_BAD_REQUEST)

            course = Courses.objects.get(id=course_id)
            enrollment, created = CourseEnrollment.objects.get_or_create(
                user=user,
                course=course
            )

            if created:
                course.no_of_enrollments += 1
                course.save()

            return Response({
                'message': 'Enrollment successful',
                'status': True,
                'data': {
                    'enrollment_id': enrollment.id,
                    'course_id': course.id,
                    'coursename': course.coursename
                }
            })
        except Courses.DoesNotExist:
            return Response({'message': 'Course not found', 'status': False}, 
                          status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'message': 'Error enrolling in course',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CourseProgressAPIView(APIView):
    def post(self, request):
        """Update course progress"""
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, 
                              status=status.HTTP_401_UNAUTHORIZED)

            enrollment_id = request.data.get('enrollment_id')
            progress = request.data.get('progress')
            if not enrollment_id or progress is None:
                return Response({'message': 'Enrollment ID and progress are required', 'status': False}, 
                              status=status.HTTP_400_BAD_REQUEST)

            enrollment = CourseEnrollment.objects.get(id=enrollment_id, user=user)
            enrollment.progress = progress
            enrollment.save()

            return Response({
                'message': 'Progress updated successfully',
                'status': True,
                'data': {
                    'enrollment_id': enrollment.id,
                    'progress': enrollment.progress
                }
            })
        except CourseEnrollment.DoesNotExist:
            return Response({'message': 'Enrollment not found', 'status': False}, 
                          status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'message': 'Error updating progress',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request):
        """Get course progress"""
        try:
            user = request.user
            if not user.is_authenticated:
                return Response({'message': 'Authentication required', 'status': False}, 
                              status=status.HTTP_401_UNAUTHORIZED)

            enrollment_id = request.query_params.get('enrollment_id')
            if not enrollment_id:
                return Response({'message': 'Enrollment ID is required', 'status': False}, 
                              status=status.HTTP_400_BAD_REQUEST)

            enrollment = CourseEnrollment.objects.get(id=enrollment_id, user=user)
            return Response({
                'message': 'Progress retrieved successfully',
                'status': True,
                'data': {
                    'enrollment_id': enrollment.id,
                    'course_id': enrollment.course.id,
                    'coursename': enrollment.course.coursename,
                    'progress': enrollment.progress,
                    'last_accessed': enrollment.enrolled_date
                }
            })
        except CourseEnrollment.DoesNotExist:
            return Response({'message': 'Enrollment not found', 'status': False}, 
                          status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'message': 'Error retrieving progress',
                'status': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

           

class StaticContentView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            # Get query parameters
            content_type = request.query_params.get('content_type')
            related_exam = request.query_params.get('related_exam')
            exam_type = request.query_params.get('exam_type')

            # Filter queryset based on parameters
            queryset = ContentModel.objects.all()
            if content_type:
                queryset = queryset.filter(content_type=content_type)
            if related_exam:
                queryset = queryset.filter(related_exam=related_exam)
            if exam_type:
                queryset = queryset.filter(exam_type=exam_type)

            # Paginate results using StandardPagination
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(queryset, request)
            total_count = queryset.count()

            # Prepare data for response
            data = [
                {
                    'id': content.id,
                    'content_name': content.content_name,
                    'related_standard': content.related_standard,
                    'content_year': content.content_year,
                    'content_type': content.content_type.id if content.content_type else None,
                    'related_exam': content.related_exam.id if content.related_exam else None,
                    'exam_type': content.exam_type.id if content.exam_type else None,
                    'file_path': content.file_path,
                    'upload_time': content.upload_time,
                    'upload_by': content.upload_by.id if content.upload_by else None,
                }
                for content in paginated_queryset
            ]

            # Return paginated response
            return paginator.get_paginated_response(data)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'An error occurred while fetching content',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

           

class SubmitAnswerView(APIView):
    def post(self, request):
        try:
            student = request.user
            file = request.FILES.get('file')
            question_text = request.POST.get('question_text', '')

            # Convert image to PDF if necessary
            if file.content_type.startswith('image/'):
                image = Image.open(file)
                pdf_bytes = io.BytesIO()
                image.save(pdf_bytes, format='PDF')
                pdf_file = ContentFile(pdf_bytes.getvalue(), name=f"{file.name}.pdf")
            else:
                pdf_file = file

            # Extract first 2 lines from PDF if question_text is not provided
            if not question_text:
                reader = PdfReader(pdf_file)
                first_page = reader.pages[0]
                question_text = '\n'.join(first_page.extract_text().splitlines()[:2])

            # Save the submission
            submission = AnswerSubmission.objects.create(
                student=student,
                question_text=question_text,
                file=pdf_file
            )

            return Response({
                'status': True,
                'message': 'Answer submitted successfully',
                'submission_id': submission.id
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error submitting answer',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

           

class EvaluateAnswerView(APIView):
    def post(self, request):
        try:
            submission_id = request.data.get('submission_id')
            evaluator_id = request.data.get('evaluator_id')

            submission = AnswerSubmission.objects.get(id=submission_id)
            submission.evaluator_id = evaluator_id
            submission.save()

            return Response({
                'status': True,
                'message': 'Answer assigned to evaluator successfully'
            }, status=status.HTTP_200_OK)

        except AnswerSubmission.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Submission not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error assigning evaluator',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

           
class FetchEvaluationsView(APIView):
    def get(self, request):
        try:
            user = request.user
            if user.role == 'student':
                evaluations = Evaluation.objects.filter(submission__student=user)
            elif user.role == 'evaluator':
                evaluations = Evaluation.objects.filter(evaluator=user)
            else:
                return Response({
                    'status': False,
                    'message': 'Unauthorized access'
                }, status=status.HTTP_403_FORBIDDEN)

            data = [{
                'evaluation_id': eval.id,
                'submission_id': eval.submission.id,
                'marks': eval.marks,
                'feedback': eval.feedback,
                'evaluated_at': eval.evaluated_at
            } for eval in evaluations]

            return Response({
                'status': True,
                'message': 'Evaluations fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching evaluations',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

           

class FetchSubmittedCopiesView(APIView):
    def get(self, request):
        try:
            user = request.user
            if user.role == 'student':
                submissions = AnswerSubmission.objects.filter(student=user)
            elif user.role == 'evaluator':
                submissions = AnswerSubmission.objects.all()
            else:
                return Response({
                    'status': False,
                    'message': 'Unauthorized access'
                }, status=status.HTTP_403_FORBIDDEN)

            data = [{
                'submission_id': sub.id,
                'question_text': sub.question_text,
                'file_url': sub.file.url,
                'submitted_at': sub.submitted_at
            } for sub in submissions]

            return Response({
                'status': True,
                'message': 'Submissions fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching submissions',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SubmitCheckedEvaluationView(APIView):
    def post(self, request):
        try:
            submission_id = request.data.get('submission_id')
            marks = request.data.get('marks')
            feedback = request.data.get('feedback')

            submission = AnswerSubmission.objects.get(id=submission_id)
            evaluation = Evaluation.objects.create(
                submission=submission,
                evaluator=request.user,
                marks=marks,
                feedback=feedback
            )

            return Response({
                'status': True,
                'message': 'Evaluation submitted successfully',
                'evaluation_id': evaluation.id
            }, status=status.HTTP_201_CREATED)

        except AnswerSubmission.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Submission not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error submitting evaluation',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)         

class FetchAllotedSubmissionsView(APIView):
    def get(self, request):
        try:
            evaluator = request.user
            submissions = AnswerSubmission.objects.filter(evaluator=evaluator)

            data = [{
                'submission_id': sub.id,
                'question_text': sub.question_text,
                'file_url': sub.file.url,
                'submitted_at': sub.submitted_at,
                'evaluated': Evaluation.objects.filter(submission=sub).exists()
            } for sub in submissions]

            return Response({
                'status': True,
                'message': 'Submissions fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching submissions',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class EvaluatorPerformanceView(APIView):
    def get(self, request):
        try:
            user = request.user
            evaluator_id = request.query_params.get('evaluator_id')

            # Check if the user is an admin or evaluator
            if user.role == 'admin' and evaluator_id:
                # Admin can fetch performance for a specific evaluator
                evaluations = Evaluation.objects.filter(evaluator_id=evaluator_id)
            elif user.role == 'evaluator':
                # Evaluator can fetch their own performance
                evaluations = Evaluation.objects.filter(evaluator=user)
            else:
                return Response({
                    'status': False,
                    'message': 'Unauthorized access'
                }, status=status.HTTP_403_FORBIDDEN)

            # Calculate performance metrics
            total_evaluations = evaluations.count()
            average_marks = evaluations.aggregate(Avg('marks'))['marks__avg'] or 0
            total_feedback = evaluations.exclude(feedback__isnull=True).count()

            # Prepare response data
            data = {
                'evaluator_id': evaluator_id if evaluator_id else user.id,
                'total_evaluations': total_evaluations,
                'average_marks': round(average_marks, 2),
                'total_feedback': total_feedback,
                'evaluations': [{
                    'evaluation_id': eval.id,
                    'submission_id': eval.submission.id,
                    'marks': eval.marks,
                    'feedback': eval.feedback,
                    'evaluated_at': eval.evaluated_at
                } for eval in evaluations]
            }

            return Response({
                'status': True,
                'message': 'Evaluator performance fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching evaluator performance',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CreateBlogView(APIView):
    def post(self, request):
        try:
            data = request.data
            blog = Blog.objects.create(
                title=data.get('title'),
                content=data.get('content'),
                author=request.user,
                category=data.get('category'),
                tags=data.get('tags', '')
            )
            return Response({
                'status': True,
                'message': 'Blog created successfully',
                'blog_id': blog.id
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error creating blog',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UpdateBlogView(APIView):
    def put(self, request):
        try:
            blog_id = request.data.get('blog_id')
            blog = Blog.objects.get(id=blog_id, author=request.user)
            data = request.data

            blog.title = data.get('title', blog.title)
            blog.content = data.get('content', blog.content)
            blog.category = data.get('category', blog.category)
            blog.tags = data.get('tags', blog.tags)
            blog.save()

            return Response({
                'status': True,
                'message': 'Blog updated successfully',
                'blog_id': blog.id
            }, status=status.HTTP_200_OK)
        except Blog.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Blog not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error updating blog',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DeleteBlogView(APIView):
    def delete(self, request):
        try:
            blog_id = request.data.get('blog_id')
            blog = Blog.objects.get(id=blog_id, author=request.user)
            blog.delete()
            return Response({
                'status': True,
                'message': 'Blog deleted successfully'
            }, status=status.HTTP_200_OK)
        except Blog.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Blog not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error deleting blog',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ListBlogsView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            queryset = Blog.objects.all()
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(queryset, request)

            data = [{
                'blog_id': blog.id,
                'title': blog.title,
                'author': blog.author.username,
                'category': blog.category,
                'created_at': blog.created_at
            } for blog in paginated_queryset]

            return paginator.get_paginated_response(data)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching blogs',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class BlogDetailsView(APIView):
    def get(self, request):
        try:
            blog_id = request.query_params.get('blog_id')
            blog = Blog.objects.get(id=blog_id)
            data = {
                'blog_id': blog.id,
                'title': blog.title,
                'content': blog.content,
                'author': blog.author.username,
                'category': blog.category,
                'tags': blog.tags.split(','),
                'created_at': blog.created_at,
                'updated_at': blog.updated_at
            }
            return Response({
                'status': True,
                'message': 'Blog details fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)
        except Blog.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Blog not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching blog details',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        

class UpdateNotificationView(APIView):
    def put(self, request):
        try:
            notification_id = request.data.get('notification_id')
            notification = UserNotification.objects.get(id=notification_id, user=request.user)
            notification.is_seen = True
            notification.save()
            return Response({
                'status': True,
                'message': 'Notification marked as seen'
            }, status=status.HTTP_200_OK)
        except UserNotification.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Notification not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error updating notification',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DeleteNotificationView(APIView):
    def delete(self, request):
        try:
            notification_id = request.data.get('notification_id')
            notification = UserNotification.objects.get(id=notification_id, user=request.user)
            notification.delete()
            return Response({
                'status': True,
                'message': 'Notification deleted successfully'
            }, status=status.HTTP_200_OK)
        except UserNotification.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Notification not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error deleting notification',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ListNotificationsView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            user = request.user
            is_for_notification_icon = request.query_params.get('for_icon', '').lower() == 'true'

            if is_for_notification_icon:
                # Fetch latest 5 notifications for the notification icon
                notifications = UserNotification.objects.filter(user=user).order_by('-notification_time')[:5]
                data = [{
                    'notification_id': notification.id,
                    'message': notification.notification_message,
                    'type': notification.type,
                    'is_seen': notification.is_seen,
                    'notification_time': notification.notification_time
                } for notification in notifications]
                return Response({
                    'status': True,
                    'message': 'Latest notifications fetched successfully',
                    'data': data
                }, status=status.HTTP_200_OK)
            else:
                # Fetch paginated notifications
                queryset = UserNotification.objects.filter(user=user).order_by('-notification_time')
                paginator = self.pagination_class()
                paginated_queryset = paginator.paginate_queryset(queryset, request)
                data = [{
                    'notification_id': notification.id,
                    'message': notification.notification_message,
                    'type': notification.type,
                    'is_seen': notification.is_seen,
                    'notification_time': notification.notification_time
                } for notification in paginated_queryset]
                return paginator.get_paginated_response(data)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching notifications',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CreateEventView(APIView):
    def post(self, request):
        try:
            data = request.data
            event = Event.objects.create(
                title=data.get('title'),
                description=data.get('description'),
                start_time=data.get('start_time'),
                end_time=data.get('end_time'),
                location=data.get('location', ''),
                organizer=request.user
            )
            return Response({
                'status': True,
                'message': 'Event created successfully',
                'event_id': event.id
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error creating event',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UpdateEventView(APIView):
    def put(self, request):
        try:
            event_id = request.data.get('event_id')
            event = Event.objects.get(id=event_id, organizer=request.user)
            data = request.data

            event.title = data.get('title', event.title)
            event.description = data.get('description', event.description)
            event.start_time = data.get('start_time', event.start_time)
            event.end_time = data.get('end_time', event.end_time)
            event.location = data.get('location', event.location)
            event.save()

            return Response({
                'status': True,
                'message': 'Event updated successfully',
                'event_id': event.id
            }, status=status.HTTP_200_OK)
        except Event.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Event not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error updating event',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DeleteEventView(APIView):
    def delete(self, request):
        try:
            event_id = request.data.get('event_id')
            event = Event.objects.get(id=event_id, organizer=request.user)
            event.delete()
            return Response({
                'status': True,
                'message': 'Event deleted successfully'
            }, status=status.HTTP_200_OK)
        except Event.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Event not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error deleting event',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ListEventsView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            queryset = Event.objects.all()
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(queryset, request)

            data = [{
                'event_id': event.id,
                'title': event.title,
                'start_time': event.start_time,
                'end_time': event.end_time,
                'location': event.location,
                'organizer': event.organizer.username
            } for event in paginated_queryset]

            return paginator.get_paginated_response(data)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching events',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class EventDetailsView(APIView):
    def get(self, request):
        try:
            event_id = request.query_params.get('event_id')
            event = Event.objects.get(id=event_id)
            data = {
                'event_id': event.id,
                'title': event.title,
                'description': event.description,
                'start_time': event.start_time,
                'end_time': event.end_time,
                'location': event.location,
                'organizer': event.organizer.username,
                'created_at': event.created_at,
                'updated_at': event.updated_at
            }
            return Response({
                'status': True,
                'message': 'Event details fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)
        except Event.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Event not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching event details',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CreateUserCalendarEventView(APIView):
    def post(self, request):
        try:
            data = request.data
            event = UserCalendarEvent.objects.create(
                user=request.user,
                title=data.get('title'),
                description=data.get('description', ''),
                start_time=data.get('start_time'),
                end_time=data.get('end_time')
            )
            return Response({
                'status': True,
                'message': 'Calendar event created successfully',
                'event_id': event.id
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error creating calendar event',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UpdateUserCalendarEventView(APIView):
    def put(self, request):
        try:
            event_id = request.data.get('event_id')
            event = UserCalendarEvent.objects.get(id=event_id, user=request.user)
            data = request.data

            event.title = data.get('title', event.title)
            event.description = data.get('description', event.description)
            event.start_time = data.get('start_time', event.start_time)
            event.end_time = data.get('end_time', event.end_time)
            event.save()

            return Response({
                'status': True,
                'message': 'Calendar event updated successfully',
                'event_id': event.id
            }, status=status.HTTP_200_OK)
        except UserCalendarEvent.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Calendar event not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error updating calendar event',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DeleteUserCalendarEventView(APIView):
    def delete(self, request):
        try:
            event_id = request.data.get('event_id')
            event = UserCalendarEvent.objects.get(id=event_id, user=request.user)
            event.delete()
            return Response({
                'status': True,
                'message': 'Calendar event deleted successfully'
            }, status=status.HTTP_200_OK)
        except UserCalendarEvent.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Calendar event not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error deleting calendar event',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ListUserCalendarEventsView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            user = request.user
            queryset = UserCalendarEvent.objects.filter(user=user).order_by('start_time')
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(queryset, request)

            data = [{
                'event_id': event.id,
                'title': event.title,
                'start_time': event.start_time,
                'end_time': event.end_time,
                'description': event.description
            } for event in paginated_queryset]

            return paginator.get_paginated_response(data)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching calendar events',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserCalendarEventDetailsView(APIView):
    def get(self, request):
        try:
            event_id = request.query_params.get('event_id')
            event = UserCalendarEvent.objects.get(id=event_id, user=request.user)
            data = {
                'event_id': event.id,
                'title': event.title,
                'description': event.description,
                'start_time': event.start_time,
                'end_time': event.end_time
            }
            return Response({
                'status': True,
                'message': 'Calendar event details fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)
        except UserCalendarEvent.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Calendar event not found or unauthorized'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching calendar event details',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
class CreateBannerView(APIView):
    def post(self, request):
        try:
            data = request.data
            banner = Banner.objects.create(
                title=data.get('title'),
                description=data.get('description', ''),
                image_path=data.get('image_path'),
                is_active=data.get('is_active', True)
            )
            return Response({
                'status': True,
                'message': 'Banner created successfully',
                'banner_id': banner.id
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error creating banner',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UpdateBannerView(APIView):
    def put(self, request):
        try:
            banner_id = request.data.get('banner_id')
            banner = Banner.objects.get(id=banner_id)
            data = request.data

            banner.title = data.get('title', banner.title)
            banner.description = data.get('description', banner.description)
            banner.image_path = data.get('image_path', banner.image_path)
            banner.is_active = data.get('is_active', banner.is_active)
            banner.save()

            return Response({
                'status': True,
                'message': 'Banner updated successfully',
                'banner_id': banner.id
            }, status=status.HTTP_200_OK)
        except Banner.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Banner not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error updating banner',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class DeleteBannerView(APIView):
    def delete(self, request):
        try:
            banner_id = request.data.get('banner_id')
            banner = Banner.objects.get(id=banner_id)
            banner.delete()
            return Response({
                'status': True,
                'message': 'Banner deleted successfully'
            }, status=status.HTTP_200_OK)
        except Banner.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Banner not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error deleting banner',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class ListBannersView(APIView):
    pagination_class = StandardPagination

    def get(self, request):
        try:
            queryset = Banner.objects.all()
            paginator = self.pagination_class()
            paginated_queryset = paginator.paginate_queryset(queryset, request)

            data = [{
                'banner_id': banner.id,
                'title': banner.title,
                'description': banner.description,
                'image_path': banner.image_path,
                'is_active': banner.is_active
            } for banner in paginated_queryset]

            return paginator.get_paginated_response(data)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching banners',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class BannerDetailsView(APIView):
    def get(self, request):
        try:
            banner_id = request.query_params.get('banner_id')
            banner = Banner.objects.get(id=banner_id)
            data = {
                'banner_id': banner.id,
                'title': banner.title,
                'description': banner.description,
                'image_path': banner.image_path,
                'is_active': banner.is_active
            }
            return Response({
                'status': True,
                'message': 'Banner details fetched successfully',
                'data': data
            }, status=status.HTTP_200_OK)
        except Banner.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Banner not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error fetching banner details',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class SubmitMcqAttemptView(APIView):
    def post(self, request):
        try:
            user = request.user
            data = request.data
            responses = data.get('responses', [])  # List of {question_id, user_answer, is_doubtful}

            results = []
            performance, created = StudentMcqPerformance.objects.get_or_create(
                user=user,
                date=timezone.now().date()
            )

            for response in responses:
                question_id = response.get('question_id')
                user_answer = response.get('user_answer', '').strip().lower()
                is_doubtful = response.get('is_doubtful', False)

                try:
                    question = Question.objects.get(id=question_id)
                    related_subject = question.related_subject.subject_name.lower().replace(' ', '_')
                    correct_answer = question.correct_option.strip().lower()
                    is_correct = user_answer == correct_answer

                    # Update the attempt and correct count based on the subject
                    if related_subject == 'ancient_history':
                        performance.ancient_history_attempt += 1
                        if is_correct:
                            performance.ancient_history_correct += 1
                    elif related_subject == 'medieval_history':
                        performance.medieval_history_attempt += 1
                        if is_correct:
                            performance.medieval_history_correct += 1
                    elif related_subject == 'modern_history':
                        performance.modern_history_attempt += 1
                        if is_correct:
                            performance.modern_history_correct += 1
                    elif related_subject == 'art_culture':
                        performance.art_culture_attempt += 1
                        if is_correct:
                            performance.art_culture_correct += 1
                    elif related_subject == 'physical_geography':
                        performance.physical_geography_attempt += 1
                        if is_correct:
                            performance.physical_geography_correct += 1
                    elif related_subject == 'indian_geography':
                        performance.indian_geography_attempt += 1
                        if is_correct:
                            performance.indian_geography_correct += 1
                    elif related_subject == 'world_geography':
                        performance.world_geography_attempt += 1
                        if is_correct:
                            performance.world_geography_correct += 1
                    elif related_subject == 'indian_polity':
                        performance.indian_polity_attempt += 1
                        if is_correct:
                            performance.indian_polity_correct += 1
                    elif related_subject == 'indian_economy':
                        performance.indian_economy_attempt += 1
                        if is_correct:
                            performance.indian_economy_correct += 1
                    elif related_subject == 'environment':
                        performance.environment_attempt += 1
                        if is_correct:
                            performance.environment_correct += 1
                    elif related_subject == 'science_tech':
                        performance.science_tech_attempt += 1
                        if is_correct:
                            performance.science_tech_correct += 1
                    elif related_subject == 'current_affairs':
                        performance.current_affairs_attempt += 1
                        if is_correct:
                            performance.current_affairs_correct += 1

                    # Add the result for this question
                    results.append({
                        'question_id': question.id,
                        'question_text': question.question,
                        'user_answer': user_answer,
                        'correct_answer': correct_answer,
                        'is_correct': is_correct,
                        'is_doubtful': is_doubtful,
                        'explanation': question.explanation
                    })

                except Question.DoesNotExist:
                    results.append({
                        'question_id': question_id,
                        'error': 'Question not found'
                    })

            # Save the updated performance
            performance.save()

            return Response({
                'status': True,
                'message': 'MCQ attempts submitted successfully',
                'results': results
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error submitting MCQ attempts',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class EvaluationFeedbackAPIView(APIView):
    def get(self, request):
        """
        Get all feedback messages for a specific evaluation
        """
        try:
            evaluation_id = request.query_params.get('evaluation_id')
            if not evaluation_id:
                return Response({
                    'status': False,
                    'message': 'Evaluation ID is required'
                }, status=status.HTTP_400_BAD_REQUEST)

            feedbacks = EvaluationFeedback.objects.filter(
                evaluation_id=evaluation_id
            ).order_by('feedback_time')

            data = [{
                'id': fb.id,
                'user_id': fb.user.id,
                'user_name': fb.user.fullname,
                'message': fb.feedback_message,
                'time': fb.feedback_time.strftime('%Y-%m-%d %H:%M:%S'),
                'is_evaluator': fb.user.is_evaluator
            } for fb in feedbacks]

            return Response({
                'status': True,
                'message': 'Feedback retrieved successfully',
                'data': data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error retrieving feedback',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def post(self, request):
        """
        Add new feedback message to an evaluation
        """
        try:
            user = request.user
            evaluation_id = request.data.get('evaluation_id')
            message = request.data.get('message')

            if not all([evaluation_id, message]):
                return Response({
                    'status': False,
                    'message': 'Evaluation ID and message are required'
                }, status=status.HTTP_400_BAD_REQUEST)

            # Check if user is either the student or evaluator
            evaluation = Evaluation.objects.get(id=evaluation_id)
            if user != evaluation.submission.submitted_by and user != evaluation.evaluator:
                return Response({
                    'status': False,
                    'message': 'Unauthorized to provide feedback'
                }, status=status.HTTP_403_FORBIDDEN)

            feedback = EvaluationFeedback.objects.create(
                evaluation_id=evaluation,
                user=user,
                feedback_message=message,
                feedback_time=timezone.now()
            )

            return Response({
                'status': True,
                'message': 'Feedback added successfully',
                'data': {
                    'id': feedback.id,
                    'time': feedback.feedback_time.strftime('%Y-%m-%d %H:%M:%S')
                }
            }, status=status.HTTP_201_CREATED)

        except Evaluation.DoesNotExist:
            return Response({
                'status': False,
                'message': 'Evaluation not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'status': False,
                'message': 'Error adding feedback',
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)