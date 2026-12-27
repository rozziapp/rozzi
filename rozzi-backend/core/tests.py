from django.test import TestCase
from django.contrib.auth.models import User
from core.models import Conversation, Message
from core.utils.moderation import censor_text, moderate_image
from rest_framework.test import APITestCase
from rest_framework import status
from PIL import Image
import io
import base64

def create_mock_image(color, width=50, height=50):
    img = Image.new('RGB', (width, height), color=color)
    buf = io.BytesIO()
    img.save(buf, format='JPEG')
    return buf.getvalue()

class ModerationTestCase(TestCase):
    def test_text_censorship_direct(self):
        # Test standard profanities
        self.assertEqual(censor_text("hello world"), "hello world")
        self.assertEqual(censor_text("you are a chutiya!"), "you are a *******!")
        self.assertEqual(censor_text("fucking bitch"), "******* *****")
        
        # Test Hinglish profanities
        self.assertEqual(censor_text("bhenchod"), "********")
        self.assertEqual(censor_text("bhen chod"), "*********")
        
        # Test leetspeak
        self.assertEqual(censor_text("chut1ya"), "*******")
        self.assertEqual(censor_text("f@ck"), "****")
        
        # Test word boundaries (should NOT censor)
        self.assertEqual(censor_text("assess"), "assess")
        self.assertEqual(censor_text("association"), "association")

    def test_message_save_auto_censor(self):
        # Create user and conversation
        user1 = User.objects.create_user(username="u1", password="pw1")
        user2 = User.objects.create_user(username="u2", password="pw2")
        conversation = Conversation.objects.create()
        conversation.participants.add(user1, user2)
        
        # Save profane message
        msg = Message.objects.create(
            conversation=conversation,
            sender=user1,
            content="this is a fucking test with chutiya words"
        )
        # Should be censored in db
        self.assertEqual(msg.content, "this is a ******* test with ******* words")

    def test_image_moderation_skin_ratio(self):
        # 1. Non-skin image (solid blue)
        blue_img = create_mock_image((0, 0, 255))
        is_safe, reason = moderate_image(blue_img)
        self.assertTrue(is_safe)
        
        # 2. Excessive skin image (solid skin-tone)
        skin_img = create_mock_image((240, 200, 180))
        is_safe, reason = moderate_image(skin_img)
        self.assertFalse(is_safe)
        self.assertIn("excessive skin exposure", reason)

class ProfilePhotoUploadAPITestCase(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testapi", password="password123")
        self.client.force_authenticate(user=self.user)

    def test_upload_safe_photo_base64(self):
        # Create solid blue image bytes
        img_bytes = create_mock_image((0, 0, 255))
        img_b64 = "data:image/jpeg;base64," + base64.b64encode(img_bytes).decode('utf-8')
        
        # Mock cloudinary upload response to avoid hitting actual internet
        from unittest.mock import patch
        with patch('cloudinary.uploader.upload') as mock_upload:
            mock_upload.return_value = {
                'secure_url': 'https://res.cloudinary.com/test/image/upload/v1/profile_1_123.jpg',
                'public_id': 'rozzi/profiles/profile_1_123'
            }
            
            response = self.client.post('/api/upload-profile-photo/', {'photo': img_b64})
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertIn('photo_url', response.data)

    def test_upload_unsafe_photo_base64(self):
        # Create solid skin color image bytes
        img_bytes = create_mock_image((240, 200, 180))
        img_b64 = "data:image/jpeg;base64," + base64.b64encode(img_bytes).decode('utf-8')
        
        # This should fail BEFORE uploading to cloudinary, returning 400
        response = self.client.post('/api/upload-profile-photo/', {'photo': img_b64})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertIn('rejected', response.data['error'])


class ReportAPITestCase(APITestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(username="reporter_user", password="password123")
        self.target_user = User.objects.create_user(username="bad_user", password="password123")
        self.client.force_authenticate(user=self.reporter)

    def test_create_user_report(self):
        data = {
            'content_type': 'user',
            'reported_user': self.target_user.id,
            'reason': 'spam',
            'description': 'Sending spam messages repeatedly.'
        }
        response = self.client.post('/api/reports/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['reason'], 'spam')
        self.assertEqual(response.data['status'], 'pending')
        self.assertEqual(response.data['reporter_username'], 'reporter_user')

    def test_duplicate_report_prevented(self):
        data = {
            'content_type': 'user',
            'reported_user': self.target_user.id,
            'reason': 'harassment',
            'description': 'Abusive language.'
        }
        first_resp = self.client.post('/api/reports/', data)
        self.assertEqual(first_resp.status_code, status.HTTP_201_CREATED)

        # Submitting the exact same pending report again should fail
        second_resp = self.client.post('/api/reports/', data)
        self.assertEqual(second_resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('detail', second_resp.data)

    def test_missing_target_validation(self):
        data = {
            'content_type': 'user',
            'reason': 'spam',
            'description': 'Missing target user'
        }
        response = self.client.post('/api/reports/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('reported_user', response.data)


class AdminAndModerationTests(TestCase):
    def setUp(self):
        from django.core.management import call_command
        from django.contrib.auth.models import Group
        from core.models import Job, JobApplication, Conversation, Report
        from payments.models import Subscription, PaymentLog

        call_command('setup_admin_groups')

        self.superuser = User.objects.create_superuser(
            username='superadmin_test',
            email='superadmin@example.com',
            password='StrongPassword123!'
        )

        self.moderator = User.objects.create_user(
            username='mod_test',
            email='mod@example.com',
            password='StrongPassword123!',
            is_staff=True
        )
        self.moderator.groups.add(Group.objects.get(name='Moderator'))

        self.support_user = User.objects.create_user(
            username='support_test',
            email='support@example.com',
            password='StrongPassword123!',
            is_staff=True
        )
        self.support_user.groups.add(Group.objects.get(name='Support'))

        self.normal_user = User.objects.create_user(
            username='google_worker',
            email='worker@gmail.com',
            first_name='Aarav',
        )
        self.normal_user.set_unusable_password()
        self.normal_user.save()
        self.normal_user.profile.google_id = 'gid_worker_999'
        self.normal_user.profile.google_email = 'worker@gmail.com'
        self.normal_user.profile.subscription_plan = 'seeker_29'
        self.normal_user.profile.save()

        self.employer = User.objects.create_user(
            username='recruiter_one',
            email='hr@company.com',
            first_name='Priya',
        )
        self.employer.set_unusable_password()
        self.employer.save()

        self.job = Job.objects.create(
            title='Backend Django Developer',
            description='Build REST APIs',
            user=self.employer,
            city='Pune',
            location='Pune, India',
            category='Technology',
            job_type='Full-time',
            status='Open',
        )
        self.application = JobApplication.objects.create(
            job=self.job,
            user=self.normal_user,
            status='Pending',
        )
        self.conversation = Conversation.objects.create()
        self.conversation.participants.add(self.employer, self.normal_user)
        self.message = Message.objects.create(
            conversation=self.conversation,
            sender=self.employer,
            content='Hello, are you available for an interview?'
        )
        self.subscription = Subscription.objects.create(
            user=self.normal_user,
            razorpay_subscription_id='sub_admin_test_1',
            plan_name='seeker_29',
            amount=29.00,
            status='active',
            is_active=True,
        )
        self.payment_log = PaymentLog.objects.create(
            user=self.normal_user,
            subscription=self.subscription,
            razorpay_payment_id='pay_admin_test_1',
            razorpay_order_id='order_admin_test_1',
            amount=29.00,
            status='captured',
        )
        self.report = Report.objects.create(
            reporter=self.normal_user,
            content_type='job',
            reported_job=self.job,
            reason='spam',
            description='Looks suspicious',
        )

    def test_admin_login_page_loads(self):
        response = self.client.get('/admin/login/')
        self.assertEqual(response.status_code, 200)

    def test_non_staff_user_cannot_access_admin(self):
        self.client.force_login(self.normal_user)
        response = self.client.get('/admin/')
        # Non-staff user is redirected to admin login page
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    def test_superuser_can_access_all_admin_changelists_without_secrets(self):
        self.client.force_login(self.superuser)
        urls = [
            '/admin/',
            '/admin/auth/user/',
            '/admin/core/job/',
            '/admin/core/jobapplication/',
            '/admin/core/conversation/',
            '/admin/core/message/',
            '/admin/core/report/',
            '/admin/payments/subscription/',
            '/admin/payments/paymentlog/',
        ]
        for url in urls:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 200, f"Failed loading {url}")
            body = resp.content.decode('utf-8')
            self.assertNotIn('placeholder_secret', body)
            self.assertNotIn('placeholder_webhook_secret', body)

    def test_user_search_and_moderation_actions(self):
        self.client.force_login(self.superuser)

        # Search by username, google_email, google_id, first_name
        for q in ['google_worker', 'worker@gmail.com', 'gid_worker_999', 'Aarav']:
            resp = self.client.get(f'/admin/auth/user/?q={q}')
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, 'google_worker')

        # Deactivate & reactivate via admin actions
        resp = self.client.post('/admin/auth/user/', {
            'action': 'deactivate_users',
            '_selected_action': [self.normal_user.id],
        })
        self.assertEqual(resp.status_code, 302)
        self.normal_user.refresh_from_db()
        self.assertFalse(self.normal_user.is_active)

        resp = self.client.post('/admin/auth/user/', {
            'action': 'reactivate_users',
            '_selected_action': [self.normal_user.id],
        })
        self.assertEqual(resp.status_code, 302)
        self.normal_user.refresh_from_db()
        self.assertTrue(self.normal_user.is_active)

    def test_job_search_filter_and_moderation_hides_from_api(self):
        self.client.force_login(self.moderator)

        # Search & filter in JobAdmin
        resp = self.client.get('/admin/core/job/?q=Backend&status__exact=Open')
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Backend Django Developer')

        # Moderator suspends job -> hidden from public API /api/jobs/
        resp = self.client.post('/admin/core/job/', {
            'action': 'mark_jobs_suspended',
            '_selected_action': [self.job.id],
        })
        self.assertEqual(resp.status_code, 302)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, 'Suspended')

        api_resp = self.client.get('/api/jobs/')
        self.assertEqual(api_resp.status_code, 200)
        job_ids = [item['id'] for item in api_resp.json().get('results', [])]
        self.assertNotIn(self.job.id, job_ids)

        # Moderator re-opens job -> visible again
        self.client.post('/admin/core/job/', {
            'action': 'make_jobs_open',
            '_selected_action': [self.job.id],
        })
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, 'Open')

    def test_application_filters_and_moderator_vs_support_permissions(self):
        # Support user can view applications and subscriptions, cannot change jobs or users
        self.client.force_login(self.support_user)
        app_resp = self.client.get('/admin/core/jobapplication/?status__exact=Pending')
        self.assertEqual(app_resp.status_code, 200)
        self.assertContains(app_resp, 'Backend Django Developer')

        sub_resp = self.client.get('/admin/payments/subscription/')
        self.assertEqual(sub_resp.status_code, 200)
        self.assertContains(sub_resp, 'sub_admin_test_1')

        pay_resp = self.client.get('/admin/payments/paymentlog/?outcome=successful')
        self.assertEqual(pay_resp.status_code, 200)
        self.assertContains(pay_resp, 'pay_admin_test_1')

        # Support cannot edit jobs or users
        self.assertEqual(self.client.get(f'/admin/core/job/{self.job.id}/change/').status_code, 200)
        job_post = self.client.post(f'/admin/core/job/{self.job.id}/change/', {'title': 'Hacked'})
        self.assertEqual(job_post.status_code, 403)
        self.assertEqual(self.client.get(f'/admin/auth/user/{self.normal_user.id}/delete/').status_code, 403)

        # Moderator cannot escalate privileges or delete users
        self.client.force_login(self.moderator)
        self.assertEqual(self.client.get(f'/admin/auth/user/{self.normal_user.id}/delete/').status_code, 403)
        mod_user_page = self.client.get(f'/admin/auth/user/{self.normal_user.id}/change/')
        self.assertEqual(mod_user_page.status_code, 200)
        # Try granting staff via action as moderator -> must be ignored/rejected
        self.client.post('/admin/auth/user/', {
            'action': 'grant_staff_access',
            '_selected_action': [self.normal_user.id],
        })
        self.normal_user.refresh_from_db()
        self.assertFalse(self.normal_user.is_staff)

    def test_report_admin_resolve_action(self):
        self.client.force_login(self.moderator)
        resp = self.client.post('/admin/core/report/', {
            'action': 'mark_reports_resolved',
            '_selected_action': [self.report.id],
        })
        self.assertEqual(resp.status_code, 302)
        self.report.refresh_from_db()
        self.assertEqual(self.report.status, 'resolved')
        self.assertEqual(self.report.moderator, self.moderator)
        self.assertIsNotNone(self.report.resolved_at)


class GoogleAndJWTRegressionTests(APITestCase):
    def test_google_login_and_jwt_profile_still_work(self):
        from unittest.mock import patch

        mock_id_info = {
            'aud': '370990896857-t1gnvm3c4n2apfu4ugpr9ccpoae580qd.apps.googleusercontent.com',
            'email': 'mobileuser@gmail.com',
            'sub': 'google_sub_mobile_123',
            'given_name': 'MobileUser',
            'picture': '',
        }
        with patch('google.oauth2.id_token.verify_oauth2_token', return_value=mock_id_info):
            auth_resp = self.client.post('/api/auth/google/', {'token': 'fake-google-id-token'})
        self.assertEqual(auth_resp.status_code, status.HTTP_200_OK)
        self.assertIn('access', auth_resp.data)
        self.assertIn('refresh', auth_resp.data)

        # Use returned JWT to call /api/me/
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {auth_resp.data['access']}")
        me_resp = self.client.get('/api/me/')
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data['email'], 'mobileuser@gmail.com')

        # Health endpoints remain reachable
        health_resp = self.client.get('/api/health/')
        self.assertEqual(health_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(health_resp.json()['status'], 'healthy')

        db_health_resp = self.client.get('/api/health/db/')
        self.assertEqual(db_health_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(db_health_resp.json()['database'], 'connected')

    def test_health_endpoint_stays_up_if_db_fails(self):
        from unittest.mock import patch

        # Basic liveness endpoint does not depend on DB
        resp = self.client.get('/api/health/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # DB readiness endpoint reports 503 when DB query fails
        with patch('django.db.connection.cursor', side_effect=Exception('DB down')):
            db_resp = self.client.get('/api/health/db/')
        self.assertEqual(db_resp.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
        self.assertEqual(db_resp.json()['database'], 'disconnected')


