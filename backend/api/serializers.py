from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.utils import timezone
from django.db import transaction
from django.db.models import Sum, Count
from datetime import timedelta


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)
    is_mentor = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2', 'first_name', 'last_name', 'is_mentor')
        extra_kwargs = {
            'first_name': {'required': True},
            'last_name': {'required': False},
            'email': {'required': True}
        }

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs

    def create(self, validated_data):
        from .models import LearnerProfile, MentorProfile
        
        # Pop is_mentor before creating user
        is_mentor = validated_data.pop('is_mentor', False)
        validated_data.pop('password2')  # Remove password2 as it's not a User field
        
        user = User.objects.create(
            username=validated_data['username'],
            email=validated_data['email'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        user.set_password(validated_data['password'])
        user.save()
        
        if is_mentor:
            # Create MentorProfile for mentors
            MentorProfile.objects.get_or_create(
                user=user,
                defaults={
                    'title': 'Mentor',
                    'hourly_rate': 10.00,
                    'about': 'New mentor on SkillMeter',
                    'skills': []
                }
            )
        else:
            # Auto-create LearnerProfile for students
            LearnerProfile.objects.get_or_create(
                user=user,
                defaults={'phone_number': '+919518380879'}
            )
        
        return user


class UserSerializer(serializers.ModelSerializer):
    isMentor = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'date_joined', 'isMentor')
        read_only_fields = ('id', 'date_joined', 'isMentor')
    
    def get_isMentor(self, obj):
        return hasattr(obj, 'mentor_profile')


from .models import (
    LearnerProfile, Course, Chapter, Concept, Roadmap, ConceptProgress,
    Assessment, AssessmentResult, DailyTask, Notification, UserProgress
)

class LearnerProfileSerializer(serializers.ModelSerializer):
    skillLevel = serializers.CharField(source='skill_level')
    learningGoals = serializers.JSONField(source='learning_goals')
    dailyStudyTime = serializers.IntegerField(source='daily_study_time')
    onboardingCompleted = serializers.BooleanField(source='onboarding_completed')

    class Meta:
        model = LearnerProfile
        fields = ('id', 'user', 'skillLevel', 'learningGoals', 'dailyStudyTime', 'onboardingCompleted')
        read_only_fields = ('user',)

class ConceptSerializer(serializers.ModelSerializer):
    videoUrl = serializers.URLField(source='video_url')
    contentType = serializers.CharField(source='content_type')

    completed = serializers.SerializerMethodField()

    class Meta:
        model = Concept
        fields = ('id', 'title', 'description', 'duration', 'videoUrl', 'notes', 'contentType', 'order', 'completed')

    def get_completed(self, obj):
        user = self.context.get('request').user if self.context.get('request') else None
        if user and user.is_authenticated:
            return ConceptProgress.objects.filter(user=user, concept=obj, completed=True).exists()
        return False

class ChapterSerializer(serializers.ModelSerializer):
    concepts = ConceptSerializer(many=True, read_only=True)
    
    class Meta:
        model = Chapter
        fields = '__all__'

class CourseSerializer(serializers.ModelSerializer):
    chapters = ChapterSerializer(many=True, read_only=True)
    estimatedHours = serializers.IntegerField(source='estimated_hours')

    class Meta:
        model = Course
        fields = ('id', 'title', 'description', 'thumbnail', 'difficulty', 'estimatedHours', 'tags', 'chapters')
        read_only_fields = ('created_at', 'updated_at')

class ConceptProgressSerializer(serializers.ModelSerializer):
    completedAt = serializers.DateTimeField(source='completed_at')

    class Meta:
        model = ConceptProgress
        fields = ('id', 'user', 'concept', 'completed', 'completedAt')
        read_only_fields = ('user',)

class RoadmapSerializer(serializers.ModelSerializer):
    course = CourseSerializer(read_only=True)
    course_id = serializers.PrimaryKeyRelatedField(
        queryset=Course.objects.all(), source='course', write_only=True
    )
    currentChapter = serializers.IntegerField(source='current_chapter', min_value=0)
    currentConcept = serializers.IntegerField(source='current_concept', min_value=0)
    startedAt = serializers.DateTimeField(source='started_at')
    lastAccessedAt = serializers.DateTimeField(source='last_accessed_at')
    
    class Meta:
        model = Roadmap
        fields = ('id', 'user', 'course', 'course_id', 'progress', 'currentChapter', 'currentConcept', 'startedAt', 'lastAccessedAt')
        read_only_fields = ('user', 'startedAt', 'lastAccessedAt')

    def validate(self, attrs):
        course = attrs.get('course') or getattr(self.instance, 'course', None)
        if not course:
            return attrs

        current_chapter = attrs.get('current_chapter', getattr(self.instance, 'current_chapter', 0))
        current_concept = attrs.get('current_concept', getattr(self.instance, 'current_concept', 0))

        chapters = list(course.chapters.all())
        if not chapters:
            if current_chapter != 0 or current_concept != 0:
                raise serializers.ValidationError(
                    {'currentChapter': 'Roadmaps without chapters must stay at chapter 0, concept 0.'}
                )
            return attrs

        if current_chapter >= len(chapters):
            raise serializers.ValidationError(
                {'currentChapter': f'Chapter index must be between 0 and {len(chapters) - 1}.'}
            )

        concept_count = chapters[current_chapter].concepts.count()
        if concept_count == 0:
            if current_concept != 0:
                raise serializers.ValidationError(
                    {'currentConcept': 'Chapters without concepts must stay at concept 0.'}
                )
            return attrs

        if current_concept >= concept_count:
            raise serializers.ValidationError(
                {'currentConcept': f'Concept index must be between 0 and {concept_count - 1}.'}
            )

        return attrs

class AssessmentSerializer(serializers.ModelSerializer):
    timeLimit = serializers.IntegerField(source='time_limit')

    class Meta:
        model = Assessment
        fields = ('id', 'concept', 'questions', 'timeLimit')

class AssessmentResultSerializer(serializers.ModelSerializer):
    completedAt = serializers.DateTimeField(source='completed_at')

    class Meta:
        model = AssessmentResult
        fields = ('id', 'user', 'assessment', 'score', 'answers', 'completedAt')
        read_only_fields = ('user', 'completedAt')

class DailyTaskSerializer(serializers.ModelSerializer):
    taskType = serializers.CharField(source='task_type')
    scheduledDate = serializers.DateField(source='scheduled_date')

    class Meta:
        model = DailyTask
        fields = ('id', 'user', 'concept', 'taskType', 'title', 'scheduledDate', 'completed')
        read_only_fields = ('user',)

class NotificationSerializer(serializers.ModelSerializer):
    notificationType = serializers.CharField(source='notification_type')
    createdAt = serializers.DateTimeField(source='created_at')

    class Meta:
        model = Notification
        fields = ('id', 'user', 'notificationType', 'title', 'message', 'read', 'createdAt')
        read_only_fields = ('user', 'createdAt')

class UserProgressSerializer(serializers.ModelSerializer):
    totalMinutesLearned = serializers.IntegerField(source='total_minutes_learned')
    totalConceptsCompleted = serializers.IntegerField(source='total_concepts_completed')
    totalAssessmentsTaken = serializers.IntegerField(source='total_assessments_taken')
    averageScore = serializers.IntegerField(source='average_score')
    currentStreak = serializers.IntegerField(source='current_streak')
    longestStreak = serializers.IntegerField(source='longest_streak')
    lastActivityDate = serializers.DateField(source='last_activity_date')
    totalCoursesEnrolled = serializers.SerializerMethodField()
    dailyProgress = serializers.SerializerMethodField()

    class Meta:
        model = UserProgress
        fields = ('id', 'user', 'totalMinutesLearned', 'totalConceptsCompleted', 'totalAssessmentsTaken', 'averageScore', 'currentStreak', 'longestStreak', 'lastActivityDate', 'totalCoursesEnrolled', 'dailyProgress')
        read_only_fields = ('user',)

    def get_totalCoursesEnrolled(self, obj):
        return obj.user.roadmaps.count()

    def get_dailyProgress(self, obj):
        today = timezone.now().date()
        daily_data = []
        
        for i in range(6, -1, -1):
            date = today - timedelta(days=i)
            # Find completed concepts for this user on this date
            completed = ConceptProgress.objects.filter(
                user=obj.user,
                completed=True,
                completed_at__date=date
            ).aggregate(
                minutes=Sum('concept__duration'),
                count=Count('id')
            )
            
            daily_data.append({
                'date': date.isoformat(),
                'minutesLearned': completed['minutes'] or 0,
                'conceptsCompleted': completed['count'] or 0
            })
            
        return daily_data

from .models import Lab

class LabSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lab
        fields = ('id', 'user', 'name', 'language', 'files', 'created_at', 'updated_at')
        read_only_fields = ('user', 'created_at', 'updated_at')


from .models import StudySession

class StudySessionSerializer(serializers.ModelSerializer):
    conceptId = serializers.PrimaryKeyRelatedField(
        source='concept',
        queryset=Concept.objects.all(),
        required=False,
        allow_null=True
    )
    conceptTitle = serializers.CharField(source='concept.title', read_only=True)
    startedAt = serializers.DateTimeField(source='started_at')
    endedAt = serializers.DateTimeField(source='ended_at', read_only=True)
    totalDuration = serializers.IntegerField(source='total_duration')
    focusDuration = serializers.IntegerField(source='focus_duration')
    distractionCount = serializers.IntegerField(source='distraction_count')
    focusPercentage = serializers.FloatField(source='focus_percentage')

    class Meta:
        model = StudySession
        fields = (
            'id', 'user', 'conceptId', 'conceptTitle', 'startedAt', 'endedAt',
            'totalDuration', 'focusDuration', 'distractionCount', 'focusPercentage'
        )
        read_only_fields = ('user', 'endedAt')


from .models import MentorProfile, MentorSlot, Booking

class MentorProfileSerializer(serializers.ModelSerializer):
    hourlyRate = serializers.DecimalField(source='hourly_rate', max_digits=10, decimal_places=2)
    totalEarnings = serializers.DecimalField(source='total_earnings', max_digits=12, decimal_places=2, read_only=True)
    averageRating = serializers.FloatField(source='average_rating', read_only=True)
    firstName = serializers.CharField(source='user.first_name', read_only=True)
    lastName = serializers.CharField(source='user.last_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)
    availability = serializers.JSONField(read_only=True)
    
    class Meta:
        model = MentorProfile
        fields = ('id', 'user', 'firstName', 'lastName', 'email', 'title', 'company', 'hourlyRate', 'about', 'skills', 'availability', 'is_verified', 'totalEarnings', 'averageRating', 'created_at')
        read_only_fields = ('user', 'is_verified', 'totalEarnings', 'averageRating')

class MentorSlotSerializer(serializers.ModelSerializer):
    startTime = serializers.DateTimeField(source='start_time')
    endTime = serializers.DateTimeField(source='end_time')
    isBooked = serializers.BooleanField(source='is_booked')

    class Meta:
        model = MentorSlot
        fields = ('id', 'mentor', 'startTime', 'endTime', 'isBooked')
        read_only_fields = ('mentor',)

class BookingSerializer(serializers.ModelSerializer):
    mentorName = serializers.CharField(source='mentor.user.get_full_name', read_only=True)
    mentorTitle = serializers.CharField(source='mentor.title', read_only=True)
    learnerName = serializers.CharField(source='learner.get_full_name', read_only=True)
    amountPaid = serializers.DecimalField(source='amount_paid', max_digits=10, decimal_places=2)
    meetingLink = serializers.URLField(source='meeting_link', read_only=True)
    scheduledStart = serializers.DateTimeField(source='scheduled_start', read_only=True, allow_null=True)
    scheduledEnd = serializers.DateTimeField(source='scheduled_end', read_only=True, allow_null=True)
    requestedStartTime = serializers.DateTimeField(write_only=True, required=False)
    durationMinutes = serializers.IntegerField(write_only=True, required=False, min_value=15, max_value=240)
    
    class Meta:
        model = Booking
        fields = (
            'id', 'learner', 'mentor', 'mentorName', 'mentorTitle', 'learnerName',
            'slot', 'status', 'meetingLink', 'topic', 'amountPaid', 'created_at',
            'scheduledStart', 'scheduledEnd', 'requestedStartTime', 'durationMinutes'
        )
        read_only_fields = ('learner', 'meetingLink', 'created_at', 'scheduledStart', 'scheduledEnd')
        extra_kwargs = {
            'slot': {'required': False, 'allow_null': True},
        }

    def validate(self, attrs):
        mentor = attrs.get('mentor') or getattr(self.instance, 'mentor', None)
        slot = attrs.get('slot')
        requested_start = attrs.get('requestedStartTime')
        duration_minutes = attrs.get('durationMinutes')

        if not slot and not requested_start:
            raise serializers.ValidationError(
                {'requestedStartTime': 'A scheduled start time is required when no mentor slot is provided.'}
            )

        if slot and requested_start:
            raise serializers.ValidationError(
                {'slot': 'Choose either an existing slot or a requested start time, not both.'}
            )

        if slot:
            if mentor and slot.mentor_id != mentor.id:
                raise serializers.ValidationError({'slot': 'Selected slot does not belong to this mentor.'})
            if slot.is_booked:
                raise serializers.ValidationError({'slot': 'Selected slot is already booked.'})
            return attrs

        if requested_start <= timezone.now():
            raise serializers.ValidationError({'requestedStartTime': 'Please choose a future session time.'})

        if duration_minutes is None:
            raise serializers.ValidationError({'durationMinutes': 'Session duration is required.'})

        if mentor is None:
            raise serializers.ValidationError({'mentor': 'Mentor is required to schedule a booking.'})

        availability = mentor.availability or {}
        has_configured_availability = any(
            isinstance(times, list) and len(times) > 0 for times in availability.values()
        )
        day_key = requested_start.strftime('%a')
        requested_time_key = requested_start.strftime('%H:%M')
        available_times = availability.get(day_key, [])

        if has_configured_availability and requested_time_key not in available_times:
            raise serializers.ValidationError(
                {'requestedStartTime': "Selected time is outside this mentor's availability."}
            )

        requested_end = requested_start + timedelta(minutes=duration_minutes)
        overlapping_bookings = MentorSlot.objects.filter(
            mentor=mentor,
            is_booked=True,
            start_time__lt=requested_end,
            end_time__gt=requested_start,
        )
        if overlapping_bookings.exists():
            raise serializers.ValidationError(
                {'requestedStartTime': 'That time is already reserved. Please choose another slot.'}
            )

        return attrs

    def create(self, validated_data):
        requested_start = validated_data.pop('requestedStartTime', None)
        duration_minutes = validated_data.pop('durationMinutes', None)
        slot = validated_data.get('slot')

        with transaction.atomic():
            if not slot and requested_start:
                mentor = validated_data['mentor']
                overlapping_slots = MentorSlot.objects.select_for_update().filter(
                    mentor=mentor,
                    is_booked=True,
                    start_time__lt=requested_start + timedelta(minutes=duration_minutes),
                    end_time__gt=requested_start,
                )
                if overlapping_slots.exists():
                    raise serializers.ValidationError(
                        {'requestedStartTime': 'That time is already reserved. Please choose another slot.'}
                    )
                slot = MentorSlot.objects.create(
                    mentor=mentor,
                    start_time=requested_start,
                    end_time=requested_start + timedelta(minutes=duration_minutes),
                    is_booked=True,
                )
                validated_data['slot'] = slot
            elif slot:
                slot = MentorSlot.objects.select_for_update().get(pk=slot.pk)
                if slot.is_booked:
                    raise serializers.ValidationError({'slot': 'Selected slot is already booked.'})
                slot.is_booked = True
                slot.save(update_fields=['is_booked'])
                validated_data['slot'] = slot

            return super().create(validated_data)

